from datetime import date, datetime, timedelta, timezone as dt_timezone
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

from accounts.models import CompletionRule
from daily_log.models import SkillEntry
from daily_log.services import (
    ArchivedSkillError,
    DateLockedError,
    DuplicateEntryError,
    create_today_skill_entry,
    get_day_completion_status,
    get_skill_weekly_summary,
    update_today_skill_entry,
)
from reflections.models import DailyReflection
from skills.models import Skill

User = get_user_model()


class DailyLogStep3Tests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='practitioner@example.com',
            email='practitioner@example.com',
            password='ledger-strong-pass-123',
        )
        self.profile = self.user.profile
        self.profile.timezone = 'Asia/Kolkata'
        self.profile.timezone_confirmed = True
        self.profile.save()

        self.skill_a = Skill.objects.create(user=self.user, name='Piano')
        self.skill_b = Skill.objects.create(user=self.user, name='Writing')
        self.client.force_login(self.user)

    def test_log_today_and_block_duplicate_submission(self):
        resp = self.client.post(
            reverse('daily_log:log_today', kwargs={'skill_id': self.skill_a.id}),
            {'minutes': 25, 'rating': 4, 'note': 'Focused scale work.'},
        )
        self.assertRedirects(
            resp,
            reverse('skills:detail', kwargs={'skill_id': self.skill_a.id}),
        )
        self.assertEqual(SkillEntry.objects.filter(skill=self.skill_a).count(), 1)

        # Second create attempt for same skill & day returns friendly 409 conflict
        dup_resp = self.client.post(
            reverse('daily_log:log_today', kwargs={'skill_id': self.skill_a.id}),
            {'minutes': 15, 'rating': 3, 'note': 'Second attempt.'},
        )
        self.assertEqual(dup_resp.status_code, 409)
        self.assertContains(
            dup_resp,
            'Already logged today for this skill.',
            status_code=409,
        )
        self.assertEqual(SkillEntry.objects.filter(skill=self.skill_a).count(), 1)

        # Different skill on the same date is allowed
        resp_b = self.client.post(
            reverse('daily_log:log_today', kwargs={'skill_id': self.skill_b.id}),
            {'minutes': 30, 'rating': 5, 'note': ''},
        )
        self.assertRedirects(
            resp_b,
            reverse('skills:detail', kwargs={'skill_id': self.skill_b.id}),
        )
        self.assertEqual(SkillEntry.objects.filter(user=self.user).count(), 2)

    def test_database_unique_constraint_enforces_one_entry_per_skill_day(self):
        d = date(2026, 12, 13)
        SkillEntry.objects.create(
            user=self.user,
            skill=self.skill_a,
            local_date=d,
            minutes=20,
            rating=4,
        )
        with self.assertRaises(IntegrityError):
            SkillEntry.objects.create(
                user=self.user,
                skill=self.skill_a,
                local_date=d,
                minutes=10,
                rating=3,
            )

    def test_past_and_future_entries_are_strictly_read_only(self):
        fixed_utc = datetime(2026, 12, 13, 12, 0, tzinfo=dt_timezone.utc)
        past_entry = SkillEntry.objects.create(
            user=self.user,
            skill=self.skill_a,
            local_date=date(2026, 12, 12),
            minutes=20,
            rating=4,
        )
        with patch('accounts.services.timezone.now', return_value=fixed_utc):
            with self.assertRaises(DateLockedError):
                update_today_skill_entry(
                    self.user,
                    self.profile,
                    past_entry,
                    minutes=45,
                    rating=5,
                )
            with self.assertRaises(DateLockedError):
                create_today_skill_entry(
                    self.user,
                    self.profile,
                    self.skill_b,
                    minutes=15,
                    rating=3,
                    target_date=date(2026, 12, 14),
                )

    def test_archived_skill_cannot_receive_entry(self):
        self.skill_a.is_archived = True
        self.skill_a.save()
        with self.assertRaises(ArchivedSkillError):
            create_today_skill_entry(
                self.user,
                self.profile,
                self.skill_a,
                minutes=15,
                rating=4,
            )

    def test_rating_and_minutes_validation(self):
        entry = SkillEntry(
            user=self.user,
            skill=self.skill_a,
            local_date=date(2026, 12, 13),
            minutes=0,
            rating=6,
        )
        with self.assertRaises(ValidationError):
            entry.full_clean()

    def test_weekly_summary_excludes_missing_days_from_average_rating(self):
        fixed_utc = datetime(2026, 12, 10, 10, 0, tzinfo=dt_timezone.utc)
        # Week starting Monday 2026-12-07 .. Sunday 2026-12-13
        SkillEntry.objects.create(
            user=self.user,
            skill=self.skill_a,
            local_date=date(2026, 12, 7),
            minutes=20,
            rating=4,
        )
        SkillEntry.objects.create(
            user=self.user,
            skill=self.skill_a,
            local_date=date(2026, 12, 9),
            minutes=40,
            rating=5,
        )

        with patch('accounts.services.timezone.now', return_value=fixed_utc):
            summary = get_skill_weekly_summary(
                self.user,
                self.profile,
                self.skill_a,
            )

        self.assertEqual(summary.week_start, date(2026, 12, 7))
        self.assertEqual(summary.week_end, date(2026, 12, 13))
        self.assertEqual(summary.total_minutes, 60)
        self.assertEqual(summary.practice_days, 2)
        self.assertEqual(summary.average_rating, 4.5)

    def test_day_completion_rules(self):
        today = date(2026, 12, 13)
        SkillEntry.objects.create(
            user=self.user,
            skill=self.skill_a,
            local_date=today,
            minutes=15,
            rating=4,
        )

        self.profile.completion_rule = CompletionRule.SKILL_OR_REFLECTION
        self.assertTrue(
            get_day_completion_status(
                self.user, self.profile, target_date=today
            ).is_complete
        )

        self.profile.completion_rule = CompletionRule.SKILL_AND_REFLECTION
        self.assertFalse(
            get_day_completion_status(
                self.user, self.profile, target_date=today
            ).is_complete
        )

        DailyReflection.objects.create(
            user=self.user,
            local_date=today,
            body='Steady session.',
        )
        self.assertTrue(
            get_day_completion_status(
                self.user, self.profile, target_date=today
            ).is_complete
        )
