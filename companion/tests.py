from datetime import date, datetime, timezone as dt_timezone
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from companion.models import (
    CharacterState,
    CompanionConversation,
    CompanionMessage,
    CompanionPreference,
    MessageRole,
)
from companion.services import (
    RATE_LIMIT_PER_MINUTE,
    build_minimal_context,
    get_or_create_companion_preferences,
    is_companion_eligible_for_prompt,
)
from reflections.models import DailyReflection
from skills.models import Skill

User = get_user_model()


class CompanionStep7Tests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='comp@example.com',
            email='comp@example.com',
            password='ledger-strong-pass-123',
        )
        self.profile = self.user.profile
        self.profile.timezone = 'Asia/Kolkata'
        self.profile.timezone_confirmed = True
        self.profile.save()

        self.skill = Skill.objects.create(user=self.user, name='Sketching')
        self.client.force_login(self.user)

    def test_companion_greeting_and_text_conversation(self):
        fixed_utc = datetime(2026, 12, 14, 17, 5, tzinfo=dt_timezone.utc)
        with patch('accounts.services.timezone.now', return_value=fixed_utc):
            get_resp = self.client.get(reverse('companion:home'))
            self.assertEqual(get_resp.status_code, 200)
            self.assertContains(get_resp, 'Hey, pause a second')
            self.assertContains(get_resp, 'Sketching')

            post_resp = self.client.post(
                reverse('companion:home'),
                {'send_message': '1', 'content': 'Work ran late and I am tired.'},
            )
            self.assertRedirects(post_resp, reverse('companion:home'))

        conv = CompanionConversation.objects.get(user=self.user)
        self.assertEqual(conv.character_state, CharacterState.ENCOURAGING)
        self.assertEqual(conv.messages.filter(role=MessageRole.USER).count(), 1)
        self.assertEqual(conv.messages.filter(role=MessageRole.COMPANION).count(), 2)

    def test_journal_context_excluded_unless_explicitly_opted_in(self):
        fixed_utc = datetime(2026, 12, 14, 12, 0, tzinfo=dt_timezone.utc)
        DailyReflection.objects.create(
            user=self.user,
            local_date=date(2026, 12, 14),
            body='Very personal reflection text.',
        )
        prefs = get_or_create_companion_preferences(self.user)
        self.assertFalse(prefs.share_journal_context)

        with patch('accounts.services.timezone.now', return_value=fixed_utc):
            ctx_default = build_minimal_context(self.user, self.profile, prefs)
            self.assertIsNone(ctx_default.today_reflection_excerpt)

            prefs.share_journal_context = True
            prefs.save()
            ctx_opt_in = build_minimal_context(self.user, self.profile, prefs)
            self.assertEqual(
                ctx_opt_in.today_reflection_excerpt,
                'Very personal reflection text.',
            )

    def test_prompt_eligibility_and_snooze_mute_disable_controls(self):
        fixed_utc = datetime(2026, 12, 14, 17, 5, tzinfo=dt_timezone.utc)
        with patch('accounts.services.timezone.now', return_value=fixed_utc):
            self.assertTrue(
                is_companion_eligible_for_prompt(self.user, self.profile)
            )

            # Snooze blocks prompt
            self.client.post(
                reverse('companion:controls'), {'action': 'snooze'}
            )
            self.assertFalse(
                is_companion_eligible_for_prompt(self.user, self.profile)
            )

            # Reset snooze, test mute & disable
            prefs = CompanionPreference.objects.get(user=self.user)
            prefs.snoozed_until = None
            prefs.save()
            self.client.post(reverse('companion:controls'), {'action': 'mute'})
            self.assertFalse(
                is_companion_eligible_for_prompt(self.user, self.profile)
            )
            self.client.post(
                reverse('companion:controls'), {'action': 'unmute'}
            )
            self.client.post(
                reverse('companion:controls'), {'action': 'disable'}
            )
            self.assertFalse(
                is_companion_eligible_for_prompt(self.user, self.profile)
            )

            # Re-enable, then complete today -> ineligible per PRD §13.3
            self.client.post(
                reverse('companion:controls'), {'action': 'enable'}
            )
            DailyReflection.objects.create(
                user=self.user,
                local_date=date(2026, 12, 14),
                body='Logged today.',
            )
            self.assertFalse(
                is_companion_eligible_for_prompt(self.user, self.profile)
            )

    def test_rate_limit_blocks_burst_requests(self):
        fixed_utc = datetime(2026, 12, 14, 17, 5, tzinfo=dt_timezone.utc)
        with patch('accounts.services.timezone.now', return_value=fixed_utc):
            conv = CompanionConversation.objects.create(
                user=self.user,
                local_date=date(2026, 12, 14),
            )
            for idx in range(RATE_LIMIT_PER_MINUTE):
                CompanionMessage.objects.create(
                    conversation=conv,
                    role=MessageRole.USER,
                    content=f'msg {idx}',
                )

            resp = self.client.post(
                reverse('companion:home'),
                {'send_message': '1', 'content': 'One too many'},
            )
        self.assertEqual(resp.status_code, 429)
        self.assertContains(resp, 'too many messages', status_code=429)


class CompanionStep8VoiceAndPersonalizationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='voice@example.com',
            email='voice@example.com',
            password='ledger-strong-pass-123',
        )
        self.profile = self.user.profile
        self.profile.display_name = 'Ananya'
        self.profile.timezone = 'Asia/Kolkata'
        self.profile.timezone_confirmed = True
        self.profile.save()

        self.skill = Skill.objects.create(user=self.user, name='Violin')
        self.client.force_login(self.user)

    def test_voice_off_by_default_and_toggles_cleanly(self):
        resp_default = self.client.get(reverse('companion:home'))
        self.assertContains(resp_default, 'Voice is off by default')
        self.assertNotContains(resp_default, 'Start speaking')

        self.client.post(
            reverse('companion:controls'),
            {
                'action': 'save_prefs',
                'companion_enabled': 'on',
                'voice_enabled': 'on',
                'ai_personalization_enabled': 'on',
            },
        )
        resp_voice = self.client.get(reverse('companion:home'))
        self.assertContains(resp_voice, 'Start speaking')
        self.assertContains(resp_voice, 'Microphone off')

    def test_chat_api_personalization_toggle_and_shame_filter(self):
        from companion.providers import sanitize_companion_reply

        self.assertNotIn(
            'worthless',
            sanitize_companion_reply('You are lazy and worthless').lower(),
        )

        prefs = get_or_create_companion_preferences(self.user)
        prefs.ai_personalization_enabled = False
        prefs.save()
        ctx_minimal = build_minimal_context(self.user, self.profile, prefs)
        self.assertEqual(ctx_minimal.display_name, '')
        self.assertEqual(ctx_minimal.active_skill_names, [])

        prefs.ai_personalization_enabled = True
        prefs.save()
        resp = self.client.post(
            reverse('companion:chat_api'),
            {'content': 'I got busy with work today.'},
        )
        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertIn('Violin', payload['companion_message'])
        self.assertEqual(payload['character_state'], CharacterState.ENCOURAGING)

    def test_transcribe_endpoint_uses_stt_abstraction(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        from companion.voice import TranscriptionResult

        audio = SimpleUploadedFile('clip.webm', b'fake-audio', content_type='audio/webm')
        # Blocked when voice_enabled=False
        denied = self.client.post(
            reverse('companion:voice_transcribe'), {'audio': audio}
        )
        self.assertEqual(denied.status_code, 403)

        prefs = get_or_create_companion_preferences(self.user)
        prefs.voice_enabled = True
        prefs.save()

        class _FakeSTT:
            name = 'fake_stt'

            def transcribe(self, audio_bytes, *, suffix='.webm'):
                return TranscriptionResult(text='Just finished 10 minutes', provider=self.name)

        audio2 = SimpleUploadedFile('clip.webm', b'fake-audio', content_type='audio/webm')
        with patch('companion.views.get_stt_provider', return_value=_FakeSTT()):
            ok_resp = self.client.post(
                reverse('companion:voice_transcribe'), {'audio': audio2}
            )
        self.assertEqual(ok_resp.status_code, 200)
        self.assertEqual(ok_resp.json()['text'], 'Just finished 10 minutes')
        self.assertEqual(ok_resp.json()['provider'], 'fake_stt')
