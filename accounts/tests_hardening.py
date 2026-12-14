import io
import tempfile
from datetime import date
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from daily_log.models import SkillEntry
from progress.models import JourneyBaseline
from reflections.models import DailyReflection
from skills.models import Skill

User = get_user_model()


class ReleaseHardeningStep9Tests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='hardening@example.com',
            email='hardening@example.com',
            password='ledger-strong-pass-123',
        )
        self.profile = self.user.profile
        self.profile.display_name = 'Ananya'
        self.profile.timezone = 'Asia/Kolkata'
        self.profile.timezone_confirmed = True
        self.profile.reduced_motion_override = True
        self.profile.save()

        self.skill = Skill.objects.create(user=self.user, name='Cello')
        SkillEntry.objects.create(
            user=self.user,
            skill=self.skill,
            local_date=date(2026, 12, 14),
            minutes=30,
            rating=5,
            note='Bow control.',
        )
        DailyReflection.objects.create(
            user=self.user,
            local_date=date(2026, 12, 14),
            body='Steady evening practice.',
        )
        JourneyBaseline.objects.create(
            user=self.user,
            active_anchor_date=date(2026, 12, 14),
        )
        self.client.force_login(self.user)

    def test_accessibility_skip_link_reduced_motion_and_security_headers(self):
        resp = self.client.get(reverse('skills:today'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Skip to main content')
        self.assertContains(resp, 'id="main-content"')
        self.assertContains(resp, 'class="reduced-motion"')
        self.assertEqual(resp['X-Frame-Options'], 'DENY')
        self.assertEqual(resp['X-Content-Type-Options'], 'nosniff')

        self.profile.reduced_motion_override = False
        self.profile.save()
        resp_motion = self.client.get(reverse('skills:today'))
        self.assertNotContains(resp_motion, 'class="reduced-motion"')

    def test_minimal_today_and_settings_omit_removed_clutter(self):
        Skill.objects.all().delete()
        today_resp = self.client.get(reverse('skills:today'))
        self.assertEqual(today_resp.status_code, 200)
        self.assertContains(today_resp, 'data-cell-day="1509"')
        self.assertContains(today_resp, 'No skills added yet.')
        self.assertNotContains(today_resp, '22:30 COMPANION CHECK-IN')
        self.assertNotContains(today_resp, 'Talk with companion')
        self.assertNotContains(today_resp, 'Open today')
        self.assertNotContains(today_resp, 'Begin your record')
        self.assertNotContains(today_resp, 'Optional daily page')

        companion_resp = self.client.get(reverse('companion:home'))
        self.assertEqual(companion_resp.status_code, 200)
        self.assertNotContains(companion_resp, '>Close<')
        self.assertNotContains(
            companion_resp,
            today_resp.context['server_today'].header_label,
        )

        settings_resp = self.client.get(reverse('notifications:settings'))
        self.assertEqual(settings_resp.status_code, 200)
        self.assertContains(settings_resp, 'Edit profile')
        self.assertContains(settings_resp, 'Sign out')
        self.assertContains(settings_resp, 'Delete account')
        self.assertNotContains(settings_resp, 'hardening@example.com')
        self.assertNotContains(settings_resp, 'Both skill entry and reflection')

    def test_backup_and_restore_round_trip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            backup_file = Path(tmpdir) / 'backup.json'
            out = io.StringIO()
            call_command(
                'backup_ledger',
                output=str(backup_file),
                stdout=out,
            )
            self.assertTrue(backup_file.exists())

            # Clear records and restore cleanly
            SkillEntry.objects.all().delete()
            DailyReflection.objects.all().delete()
            Skill.objects.all().delete()
            JourneyBaseline.objects.all().delete()

            call_command(
                'restore_ledger',
                str(backup_file),
                flush=True,
                stdout=out,
            )

        restored_user = User.objects.get(email='hardening@example.com')
        self.assertEqual(restored_user.profile.timezone, 'Asia/Kolkata')
        self.assertEqual(Skill.objects.filter(user=restored_user).count(), 1)
        self.assertEqual(
            SkillEntry.objects.filter(user=restored_user).count(), 1
        )
        self.assertEqual(
            DailyReflection.objects.filter(user=restored_user).count(), 1
        )
        self.assertEqual(
            JourneyBaseline.objects.filter(user=restored_user).count(), 1
        )

    def test_dispatch_reminders_command_runs_cleanly(self):
        out = io.StringIO()
        call_command('dispatch_reminders', stdout=out)
        self.assertIn('Evaluated reminders', out.getvalue())
