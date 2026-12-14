from datetime import datetime, timezone as dt_timezone
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from accounts.models import CompletionRule, Profile
from accounts.services import get_server_today

User = get_user_model()


class AccountsStep1Tests(TestCase):
    def test_signup_creates_profile_and_redirects_to_timezone_onboarding(self):
        response = self.client.post(
            reverse('accounts:signup'),
            {
                'email': 'ananya@example.com',
                'password1': 'ledger-strong-pass-123',
                'password2': 'ledger-strong-pass-123',
            },
        )
        self.assertRedirects(response, reverse('accounts:timezone_onboarding'))
        user = User.objects.get(email='ananya@example.com')
        self.assertTrue(Profile.objects.filter(user=user).exists())
        self.assertFalse(user.profile.timezone_confirmed)

    def test_unconfirmed_timezone_blocks_today_until_confirmed(self):
        user = User.objects.create_user(
            username='user@example.com',
            email='user@example.com',
            password='ledger-strong-pass-123',
        )
        self.client.force_login(user)

        resp = self.client.get(reverse('skills:today'))
        self.assertRedirects(resp, reverse('accounts:timezone_onboarding'))

        confirm_resp = self.client.post(
            reverse('accounts:timezone_onboarding'),
            {
                'display_name': 'Ananya',
                'timezone': 'Asia/Kolkata',
                'completion_rule': CompletionRule.SKILL_OR_REFLECTION,
                'week_start_day': '1',
                'reduced_motion_choice': '',
            },
        )
        self.assertRedirects(confirm_resp, reverse('skills:today'))
        user.profile.refresh_from_db()
        self.assertTrue(user.profile.timezone_confirmed)
        self.assertEqual(user.profile.timezone, 'Asia/Kolkata')

    def test_invalid_iana_timezone_rejected(self):
        user = User.objects.create_user(
            username='tz@example.com',
            email='tz@example.com',
            password='ledger-strong-pass-123',
        )
        profile = user.profile
        profile.timezone = 'Mars/Olympus'
        with self.assertRaises(ValidationError):
            profile.full_clean()

    def test_server_today_uses_configured_iana_timezone(self):
        user = User.objects.create_user(
            username='clock@example.com',
            email='clock@example.com',
            password='ledger-strong-pass-123',
        )
        profile = user.profile
        profile.timezone = 'Asia/Kolkata'
        profile.save()

        # 2026-12-13 20:00 UTC == 2026-12-14 01:30 IST (+05:30)
        fixed_utc = datetime(2026, 12, 13, 20, 0, tzinfo=dt_timezone.utc)
        with patch('accounts.services.timezone.now', return_value=fixed_utc):
            today_ist = get_server_today(profile)
        self.assertEqual(today_ist.local_date.isoformat(), '2026-12-14')

        profile.timezone = 'America/New_York'
        profile.save()
        with patch('accounts.services.timezone.now', return_value=fixed_utc):
            today_nyc = get_server_today(profile)
        self.assertEqual(today_nyc.local_date.isoformat(), '2026-12-13')

    def test_anonymous_user_redirected_from_protected_routes(self):
        resp = self.client.get(reverse('skills:today'))
        self.assertRedirects(
            resp,
            f"{reverse('accounts:signin')}?next={reverse('skills:today')}",
        )
