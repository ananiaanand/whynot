from datetime import date, datetime, timezone as dt_timezone
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from daily_log.models import SkillEntry
from reflections.models import DailyReflection
from skills.models import Skill

User = get_user_model()


class CalendarStep4Tests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='cal@example.com',
            email='cal@example.com',
            password='ledger-strong-pass-123',
        )
        self.profile = self.user.profile
        self.profile.timezone = 'Asia/Kolkata'
        self.profile.timezone_confirmed = True
        self.profile.week_start_day = 1
        self.profile.save()

        self.other_user = User.objects.create_user(
            username='stranger@example.com',
            email='stranger@example.com',
            password='ledger-strong-pass-123',
        )
        self.other_user.profile.timezone = 'UTC'
        self.other_user.profile.timezone_confirmed = True
        self.other_user.profile.save()

        self.active_skill = Skill.objects.create(
            user=self.user, name='Watercolor'
        )
        self.archived_skill = Skill.objects.create(
            user=self.user, name='Chess', is_archived=True
        )
        self.other_skill = Skill.objects.create(
            user=self.other_user, name='Secret Skill'
        )

        # Past logs (including archived skill history!)
        SkillEntry.objects.create(
            user=self.user,
            skill=self.archived_skill,
            local_date=date(2026, 12, 10),
            minutes=35,
            rating=5,
            note='Endgame study.',
        )
        DailyReflection.objects.create(
            user=self.user,
            local_date=date(2026, 12, 10),
            body='Clear focus in the evening.',
        )
        # Other user's entry on same date must never leak
        SkillEntry.objects.create(
            user=self.other_user,
            skill=self.other_skill,
            local_date=date(2026, 12, 10),
            minutes=60,
            rating=5,
        )

        self.client.force_login(self.user)

    def test_today_selection_is_editable_and_shows_unlogged_skills(self):
        fixed_utc = datetime(2026, 12, 14, 12, 0, tzinfo=dt_timezone.utc)
        with patch('accounts.services.timezone.now', return_value=fixed_utc):
            resp = self.client.get(reverse('ledger_calendar:home'))

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'TODAY · EDITABLE')
        self.assertContains(resp, 'Log Watercolor')
        self.assertNotContains(resp, 'Log Chess')
        self.assertNotContains(resp, 'Secret Skill')

    def test_past_date_shows_readonly_history_and_archived_skill_records(self):
        fixed_utc = datetime(2026, 12, 14, 12, 0, tzinfo=dt_timezone.utc)
        with patch('accounts.services.timezone.now', return_value=fixed_utc):
            resp = self.client.get(
                f"{reverse('ledger_calendar:home')}?year=2026&month=12&date=2026-12-10"
            )
            post_resp = self.client.post(
                f"{reverse('ledger_calendar:home')}?year=2026&month=12&date=2026-12-10"
            )

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'READ ONLY')
        self.assertContains(resp, 'Chess')
        self.assertContains(resp, 'Endgame study.')
        self.assertContains(resp, 'Clear focus in the evening.')
        self.assertNotContains(resp, 'Secret Skill')
        self.assertNotContains(resp, 'Edit today')
        self.assertEqual(post_resp.status_code, 403)

    def test_future_date_shows_locked_preview_and_rejects_post(self):
        fixed_utc = datetime(2026, 12, 14, 12, 0, tzinfo=dt_timezone.utc)
        with patch('accounts.services.timezone.now', return_value=fixed_utc):
            resp = self.client.get(
                f"{reverse('ledger_calendar:home')}?year=2026&month=12&date=2026-12-20"
            )
            post_resp = self.client.post(
                f"{reverse('ledger_calendar:home')}?year=2026&month=12&date=2026-12-20"
            )

        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Not yet — this day is ahead')
        self.assertContains(resp, 'LOCKED · AHEAD')
        self.assertEqual(post_resp.status_code, 403)

    def test_accessible_list_view_and_sunday_week_start(self):
        self.profile.week_start_day = 0
        self.profile.save()

        fixed_utc = datetime(2026, 12, 14, 12, 0, tzinfo=dt_timezone.utc)
        with patch('accounts.services.timezone.now', return_value=fixed_utc):
            grid_resp = self.client.get(reverse('ledger_calendar:home'))
            list_resp = self.client.get(
                f"{reverse('ledger_calendar:home')}?view=list"
            )

        self.assertEqual(
            grid_resp.context['month_data'].weekday_headers[0],
            'Sun',
        )
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, 'Month day list')
        self.assertContains(list_resp, '35 min')
