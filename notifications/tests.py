import io
import json
import zipfile
from datetime import date, datetime, time, timezone as dt_timezone
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from daily_log.models import SkillEntry
from notifications.models import (
    NotificationEvent,
    NotificationKind,
    NotificationStatus,
)
from notifications.services import (
    evaluate_due_reminders_for_user,
    get_or_create_notification_preferences,
)
from reflections.models import DailyReflection
from skills.models import Skill

User = get_user_model()


class NotificationsAndExportStep6Tests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='notify@example.com',
            email='notify@example.com',
            password='ledger-strong-pass-123',
        )
        self.profile = self.user.profile
        self.profile.timezone = 'Asia/Kolkata'
        self.profile.timezone_confirmed = True
        self.profile.save()

        self.other_user = User.objects.create_user(
            username='other@example.com',
            email='other@example.com',
            password='ledger-strong-pass-123',
        )
        self.other_user.profile.timezone = 'UTC'
        self.other_user.profile.timezone_confirmed = True
        self.other_user.profile.save()

        self.skill = Skill.objects.create(user=self.user, name='Guitar')
        self.other_skill = Skill.objects.create(
            user=self.other_user, name='Other Secret Skill'
        )
        self.client.force_login(self.user)

    def test_2200_and_2230_suppressed_when_day_is_complete(self):
        # 2026-12-14 22:35 IST == 2026-12-14 17:05 UTC
        fixed_utc = datetime(2026, 12, 14, 17, 5, tzinfo=dt_timezone.utc)
        DailyReflection.objects.create(
            user=self.user,
            local_date=date(2026, 12, 14),
            body='Done for today.',
        )

        with patch('accounts.services.timezone.now', return_value=fixed_utc):
            delivered = evaluate_due_reminders_for_user(
                self.user, self.profile
            )

        delivered_kinds = {ev.kind for ev in delivered}
        self.assertIn(NotificationKind.MORNING, delivered_kinds)
        self.assertIn(NotificationKind.EVENING, delivered_kinds)
        self.assertNotIn(NotificationKind.CHECKIN_2200, delivered_kinds)
        self.assertNotIn(NotificationKind.COMPANION_2230, delivered_kinds)

        checkin = NotificationEvent.objects.get(
            user=self.user,
            local_date=date(2026, 12, 14),
            kind=NotificationKind.CHECKIN_2200,
        )
        self.assertEqual(checkin.status, NotificationStatus.SUPPRESSED)

    def test_deduplication_and_acknowledge_when_incomplete(self):
        # 2026-12-14 22:10 IST == 2026-12-14 16:40 UTC
        fixed_utc = datetime(2026, 12, 14, 16, 40, tzinfo=dt_timezone.utc)
        with patch('accounts.services.timezone.now', return_value=fixed_utc):
            first = evaluate_due_reminders_for_user(self.user, self.profile)
            second = evaluate_due_reminders_for_user(self.user, self.profile)

        self.assertEqual(len(first), 3)  # morning, evening, checkin_2200
        self.assertEqual(len(second), 0)  # strictly deduplicated

        checkin = NotificationEvent.objects.get(
            user=self.user,
            local_date=date(2026, 12, 14),
            kind=NotificationKind.CHECKIN_2200,
        )
        ack_resp = self.client.post(
            reverse('notifications:acknowledge', kwargs={'event_id': checkin.id})
        )
        self.assertRedirects(ack_resp, reverse('notifications:centre'))
        checkin.refresh_from_db()
        self.assertEqual(checkin.status, NotificationStatus.ACKNOWLEDGED)

    def test_quiet_hours_blocks_delivery(self):
        prefs = get_or_create_notification_preferences(self.user)
        prefs.quiet_hours_enabled = True
        prefs.quiet_start = time(22, 0)
        prefs.quiet_end = time(8, 0)
        prefs.save()

        # 22:15 IST == 16:45 UTC (inside overnight quiet hours)
        fixed_utc = datetime(2026, 12, 14, 16, 45, tzinfo=dt_timezone.utc)
        with patch('accounts.services.timezone.now', return_value=fixed_utc):
            events = evaluate_due_reminders_for_user(self.user, self.profile)

        self.assertEqual(events, [])
        self.assertEqual(NotificationEvent.objects.count(), 0)

    def test_json_and_csv_exports_include_only_current_user_data(self):
        SkillEntry.objects.create(
            user=self.user,
            skill=self.skill,
            local_date=date(2026, 12, 14),
            minutes=20,
            rating=5,
            note='Chord changes.',
        )
        SkillEntry.objects.create(
            user=self.other_user,
            skill=self.other_skill,
            local_date=date(2026, 12, 14),
            minutes=50,
            rating=5,
        )

        json_resp = self.client.get(reverse('notifications:export_json'))
        self.assertEqual(json_resp.status_code, 200)
        data = json.loads(json_resp.content.decode('utf-8'))
        self.assertEqual(len(data['skills']), 1)
        self.assertEqual(data['skills'][0]['name'], 'Guitar')
        self.assertEqual(len(data['skill_entries']), 1)

        csv_resp = self.client.get(reverse('notifications:export_csv'))
        self.assertEqual(csv_resp.status_code, 200)
        zf = zipfile.ZipFile(io.BytesIO(csv_resp.content))
        self.assertIn('skills.csv', zf.namelist())
        self.assertIn('skill_entries.csv', zf.namelist())
        skills_csv = zf.read('skills.csv').decode('utf-8')
        self.assertIn('Guitar', skills_csv)
        self.assertNotIn('Other Secret Skill', skills_csv)

    def test_account_deletion_requires_confirmation_and_cascades(self):
        bad_resp = self.client.post(
            reverse('notifications:delete_account'),
            {'confirm_phrase': 'nope', 'password': 'wrong'},
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertTrue(User.objects.filter(id=self.user.id).exists())

        ok_resp = self.client.post(
            reverse('notifications:delete_account'),
            {'confirm_phrase': 'DELETE', 'password': 'ledger-strong-pass-123'},
        )
        self.assertRedirects(ok_resp, reverse('accounts:signin'))
        self.assertFalse(User.objects.filter(id=self.user.id).exists())
        self.assertEqual(Skill.objects.filter(user=self.other_user).count(), 1)
