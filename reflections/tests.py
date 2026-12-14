from datetime import date, datetime, timezone as dt_timezone
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from reflections.models import DailyReflection

User = get_user_model()


class ReflectionsStep3Tests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='writer@example.com',
            email='writer@example.com',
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

        self.client.force_login(self.user)

    def test_upsert_today_reflection_without_requiring_skill_entry(self):
        fixed_utc = datetime(2026, 12, 13, 12, 0, tzinfo=dt_timezone.utc)
        with patch('accounts.services.timezone.now', return_value=fixed_utc):
            resp = self.client.post(
                reverse('reflections:home'),
                {'body': 'First field note.'},
            )
            self.assertEqual(resp.status_code, 200)
            self.assertNotContains(resp, 'Independent of your skill logs.')
            self.assertEqual(DailyReflection.objects.count(), 1)
            self.assertEqual(
                DailyReflection.objects.get().local_date,
                date(2026, 12, 13),
            )

            # Updating today's note keeps exactly one record for today
            resp_update = self.client.post(
                reverse('reflections:autosave'),
                {'body': 'Updated field note.', 'local_date': '2026-12-13'},
            )
            self.assertEqual(resp_update.status_code, 200)
            self.assertEqual(DailyReflection.objects.count(), 1)
            self.assertEqual(
                DailyReflection.objects.get().body,
                'Updated field note.',
            )

    def test_past_and_future_reflections_locked_for_writes(self):
        fixed_utc = datetime(2026, 12, 13, 12, 0, tzinfo=dt_timezone.utc)
        DailyReflection.objects.create(
            user=self.user,
            local_date=date(2026, 12, 12),
            body='Yesterday page.',
        )

        with patch('accounts.services.timezone.now', return_value=fixed_utc):
            past_get = self.client.get(
                reverse('reflections:by_date', kwargs={'target_date': '2026-12-12'})
            )
            self.assertEqual(past_get.status_code, 200)
            self.assertContains(past_get, 'READ ONLY')
            self.assertContains(past_get, 'Yesterday page.')

            past_post = self.client.post(
                reverse('reflections:by_date', kwargs={'target_date': '2026-12-12'}),
                {'body': 'Trying to rewrite history.'},
            )
            self.assertEqual(past_post.status_code, 403)
            self.assertEqual(
                DailyReflection.objects.get(local_date=date(2026, 12, 12)).body,
                'Yesterday page.',
            )

            autosave_past = self.client.post(
                reverse('reflections:autosave'),
                {'body': 'Rewrite attempt', 'local_date': '2026-12-12'},
            )
            self.assertEqual(autosave_past.status_code, 403)

            future_get = self.client.get(
                reverse('reflections:by_date', kwargs={'target_date': '2026-12-14'})
            )
            self.assertEqual(future_get.status_code, 200)
            self.assertContains(future_get, 'Not yet')

            future_post = self.client.post(
                reverse('reflections:by_date', kwargs={'target_date': '2026-12-14'}),
                {'body': 'Future note'},
            )
            self.assertEqual(future_post.status_code, 403)

    def test_user_cannot_read_other_users_reflection(self):
        DailyReflection.objects.create(
            user=self.other_user,
            local_date=date(2026, 12, 12),
            body='Secret note.',
        )
        resp = self.client.get(
            reverse('reflections:by_date', kwargs={'target_date': '2026-12-12'})
        )
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, 'Secret note.')
