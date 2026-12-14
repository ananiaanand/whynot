from datetime import date, datetime, timezone as dt_timezone
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from daily_log.models import SkillEntry
from progress.models import BaselineStatus, JourneyBaseline
from progress.services import build_journey_grid, get_or_create_journey_baseline
from reflections.models import DailyReflection
from skills.models import Skill

User = get_user_model()


class JourneyStep5Tests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='journey@example.com',
            email='journey@example.com',
            password='ledger-strong-pass-123',
        )
        self.profile = self.user.profile
        self.profile.timezone = 'Asia/Kolkata'
        self.profile.timezone_confirmed = True
        self.profile.save()

        self.skill = Skill.objects.create(user=self.user, name='Drawing')
        self.client.force_login(self.user)

    def test_initial_grid_has_488_grey_past_and_1021_orange_upcoming_as_of_today(self):
        fixed_utc = datetime(2026, 12, 14, 12, 0, tzinfo=dt_timezone.utc)
        with patch('accounts.services.timezone.now', return_value=fixed_utc):
            grid = build_journey_grid(self.user, self.profile)

        self.assertEqual(len(grid.cells), 1509)
        self.assertEqual(grid.baseline_days, 488)
        self.assertEqual(grid.total_completed_days, 488)
        self.assertEqual(grid.orange_days_count, 1021)
        self.assertEqual(grid.upcoming_days, 1020)
        self.assertEqual(len(grid.bands), 4)
        self.assertIsNotNone(grid.today_cell)
        self.assertEqual(grid.today_cell.index, 489)
        self.assertEqual(grid.today_cell.state, 'today_open')
        # First 488 are grey past baseline; last 1,021 are orange (today_open + upcoming)
        self.assertTrue(all(c.state == 'completed_baseline' for c in grid.cells[:488]))
        self.assertTrue(
            all(c.state in ('today_open', 'upcoming') for c in grid.cells[488:])
        )
        # Never fabricate historical skill/reflection logs
        self.assertEqual(SkillEntry.objects.filter(user=self.user).count(), 0)
        self.assertEqual(DailyReflection.objects.filter(user=self.user).count(), 0)

    def test_completing_today_moves_today_cell_to_grey_completed_state(self):
        fixed_utc = datetime(2026, 12, 14, 12, 0, tzinfo=dt_timezone.utc)
        with patch('accounts.services.timezone.now', return_value=fixed_utc):
            get_or_create_journey_baseline(self.user, self.profile)
            DailyReflection.objects.create(
                user=self.user,
                local_date=date(2026, 12, 14),
                body='First live mark.',
            )
            grid = build_journey_grid(self.user, self.profile)

        self.assertEqual(grid.total_completed_days, 489)
        self.assertEqual(grid.orange_days_count, 1020)
        self.assertEqual(grid.live_completed_days, 1)
        self.assertEqual(grid.today_cell.state, 'today_completed')

    def test_time_passing_without_update_marks_missed_not_completed(self):
        day_one = datetime(2026, 12, 14, 12, 0, tzinfo=dt_timezone.utc)
        day_three = datetime(2026, 12, 16, 12, 0, tzinfo=dt_timezone.utc)

        with patch('accounts.services.timezone.now', return_value=day_one):
            get_or_create_journey_baseline(self.user, self.profile)

        with patch('accounts.services.timezone.now', return_value=day_three):
            grid = build_journey_grid(self.user, self.profile)

        self.assertEqual(grid.total_completed_days, 488)
        self.assertEqual(grid.missed_days, 2)
        self.assertEqual(grid.today_cell.index, 491)
        self.assertEqual(grid.today_cell.state, 'today_open')

    def test_setting_explicit_start_date_updates_dated_baseline_and_renders_one_view(self):
        fixed_utc = datetime(2026, 12, 14, 12, 0, tzinfo=dt_timezone.utc)
        with patch('accounts.services.timezone.now', return_value=fixed_utc):
            resp = self.client.post(
                reverse('progress:journey'),
                {'start_date': '2025-08-13'},
            )
            self.assertRedirects(resp, reverse('skills:today'))
            baseline = JourneyBaseline.objects.get(user=self.user)
            self.assertEqual(baseline.status, BaselineStatus.DATED)
            self.assertEqual(baseline.start_date, date(2025, 8, 13))

            page = self.client.get(reverse('skills:today'))
            self.assertEqual(page.status_code, 200)
            self.assertContains(page, '488 past · 1021 upcoming')
            self.assertContains(page, 'data-cell-day="1509"')
            self.assertNotContains(page, 'gh-scroll')
