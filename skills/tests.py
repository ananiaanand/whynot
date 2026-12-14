from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from skills.models import Skill, SkillAccent, SkillIcon

User = get_user_model()


class SkillsStep2Tests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='owner@example.com',
            email='owner@example.com',
            password='ledger-strong-pass-123',
        )
        self.user.profile.timezone = 'Asia/Kolkata'
        self.user.profile.timezone_confirmed = True
        self.user.profile.save()

        self.other_user = User.objects.create_user(
            username='other@example.com',
            email='other@example.com',
            password='ledger-strong-pass-123',
        )
        self.other_user.profile.timezone = 'UTC'
        self.other_user.profile.timezone_confirmed = True
        self.other_user.profile.save()

        self.client.force_login(self.user)

    def test_create_rename_archive_and_reactivate_skill(self):
        create_resp = self.client.post(
            reverse('skills:create'),
            {
                'name': '  Piano sight-reading  ',
                'category': 'Music',
                'description': '20 minutes of unfamiliar score reading.',
                'icon': SkillIcon.MUSIC,
                'accent_color': SkillAccent.ORANGE,
            },
        )
        skill = Skill.objects.get(user=self.user)
        self.assertEqual(skill.name, 'Piano sight-reading')
        self.assertRedirects(
            create_resp,
            reverse('skills:detail', kwargs={'skill_id': skill.id}),
        )

        # Visible on Today and Skills list
        today_resp = self.client.get(reverse('skills:today'))
        self.assertContains(today_resp, 'Piano sight-reading')

        edit_resp = self.client.post(
            reverse('skills:edit', kwargs={'skill_id': skill.id}),
            {
                'name': 'Classical piano sight-reading',
                'category': 'Music',
                'description': 'Updated description.',
                'icon': SkillIcon.MUSIC,
                'accent_color': SkillAccent.SOFT_ORANGE,
            },
        )
        self.assertRedirects(
            edit_resp,
            reverse('skills:detail', kwargs={'skill_id': skill.id}),
        )
        skill.refresh_from_db()
        self.assertEqual(skill.name, 'Classical piano sight-reading')

        # Archive preserves skill & removes from Today active list
        archive_resp = self.client.post(
            reverse('skills:archive', kwargs={'skill_id': skill.id})
        )
        self.assertRedirects(archive_resp, reverse('skills:list'))
        skill.refresh_from_db()
        self.assertTrue(skill.is_archived)

        today_after_archive = self.client.get(reverse('skills:today'))
        self.assertNotContains(today_after_archive, 'Classical piano sight-reading')

        # Still viewable on detail page & listed in collapsed archived section
        detail_resp = self.client.get(
            reverse('skills:detail', kwargs={'skill_id': skill.id})
        )
        self.assertEqual(detail_resp.status_code, 200)
        list_resp = self.client.get(reverse('skills:list'))
        self.assertContains(list_resp, 'Archived skills (1)')

        # Reactivate restores to active list
        reactivate_resp = self.client.post(
            reverse('skills:reactivate', kwargs={'skill_id': skill.id})
        )
        self.assertRedirects(reactivate_resp, reverse('skills:list'))
        skill.refresh_from_db()
        self.assertFalse(skill.is_archived)

    def test_blank_skill_name_rejected(self):
        resp = self.client.post(
            reverse('skills:create'),
            {
                'name': '   ',
                'category': 'Craft',
                'description': '',
                'icon': SkillIcon.SPARK,
                'accent_color': SkillAccent.ORANGE,
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Skill.objects.count(), 0)

    def test_user_isolation_prevents_accessing_another_users_skill(self):
        other_skill = Skill.objects.create(
            user=self.other_user,
            name='Private Skill',
        )
        for url_name in ('skills:detail', 'skills:edit', 'skills:archive'):
            resp = self.client.get(
                reverse(url_name, kwargs={'skill_id': other_skill.id})
            )
            self.assertEqual(resp.status_code, 404)

        reactivate_resp = self.client.post(
            reverse('skills:reactivate', kwargs={'skill_id': other_skill.id})
        )
        self.assertEqual(reactivate_resp.status_code, 404)
