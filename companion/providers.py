import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Protocol

from .models import CharacterState

_DISALLOWED_SHAME_PHRASES = (
    'lazy',
    'worthless',
    'failure',
    'pathetic',
    'ashamed',
    'you always fail',
)


@dataclass(frozen=True)
class CompanionPromptContext:
    has_update_today: bool
    display_name: str
    active_skill_names: list[str]
    recent_practice_days: int
    today_reflection_excerpt: str | None


@dataclass(frozen=True)
class ProviderReply:
    content: str
    suggested_action: str
    character_state: str
    provider_name: str


class CompanionLLMProvider(Protocol):
    name: str

    def generate_reply(
        self,
        *,
        user_message: str,
        context: CompanionPromptContext,
    ) -> ProviderReply: ...


def sanitize_companion_reply(text: str) -> str:
    cleaned = (text or '').strip()
    if not cleaned:
        return (
            "Let's keep this simple and kind. Choose one 5-minute action or write two lines in today's field note."
        )
    lowered = cleaned.lower()
    if any(phrase in lowered for phrase in _DISALLOWED_SHAME_PHRASES):
        return (
            "Let's keep this simple and kind. Choose one 5-minute action or write two lines in today's field note."
        )
    return cleaned


def _build_system_instruction(context: CompanionPromptContext) -> str:
    skill_line = (
        ', '.join(context.active_skill_names)
        if context.active_skill_names
        else 'none listed yet'
    )
    parts = [
        'You are the Practice Ledger companion: warm, clear, witty, direct, and never shaming.',
        'Ask what is blocking progress if needed, acknowledge the user honestly, and offer ONE small concrete next step.',
        'Never claim to know what the user was doing unless they told you.',
        f'Context: today_has_update={context.has_update_today}; active_skills={skill_line}; recent_7d_days={context.recent_practice_days}.',
    ]
    if context.display_name:
        parts.append(f'User preferred name: {context.display_name}.')
    if context.today_reflection_excerpt:
        parts.append(
            f'User explicitly opted-in today note excerpt: {context.today_reflection_excerpt}'
        )
    parts.append(
        'Respond strictly as JSON with keys "content" (1-2 short sentences) and "suggested_action" (max 5 words).'
    )
    return ' '.join(parts)


class RuleBasedCompanionProvider:
    name = 'rule_based'

    def generate_reply(
        self,
        *,
        user_message: str,
        context: CompanionPromptContext,
    ) -> ProviderReply:
        cleaned = user_message.strip().lower()
        lead_skill = (
            context.active_skill_names[0] if context.active_skill_names else ''
        )
        name_prefix = f'{context.display_name}, ' if context.display_name else ''

        if context.has_update_today:
            return ProviderReply(
                content=(
                    f"{name_prefix}you already left a mark in today's record. "
                    'Add a closing line to your field note if you like, or rest well.'
                ).strip(),
                suggested_action='Open today’s field note',
                character_state=CharacterState.ENCOURAGING,
                provider_name=self.name,
            )

        if any(
            w in cleaned
            for w in ('tired', 'exhausted', 'drain', 'sleep', 'burnout', 'low energy')
        ):
            return ProviderReply(
                content=(
                    f"{name_prefix}running low on battery is real. "
                    "Don't force a big session; write two honest lines in today's field note and call the day complete."
                ),
                suggested_action='Write a 2-line field note',
                character_state=CharacterState.ENCOURAGING,
                provider_name=self.name,
            )

        if any(
            w in cleaned
            for w in ('busy', 'late', 'no time', 'work', 'overwhelm', 'stuck')
        ):
            if lead_skill:
                return ProviderReply(
                    content=(
                        f"{name_prefix}days fill up fast. "
                        f'Could we shrink {lead_skill} to 5 focused minutes right now, or save a quick field note?'
                    ),
                    suggested_action=f'Log 5 minutes of {lead_skill}',
                    character_state=CharacterState.ENCOURAGING,
                    provider_name=self.name,
                )
            return ProviderReply(
                content=(
                    f'{name_prefix}days fill up fast. '
                    "Pick one tiny 5-minute pass, or leave one line in today's field note."
                ),
                suggested_action='Write a quick field note',
                character_state=CharacterState.ENCOURAGING,
                provider_name=self.name,
            )

        if any(
            w in cleaned for w in ('ready', 'ok', 'yes', 'let', 'start', 'try', '5 min')
        ):
            if lead_skill:
                return ProviderReply(
                    content=(
                        f'Nice—keep the bar low and clear. '
                        f'Five steady minutes on {lead_skill}, then log it straight into the ledger.'
                    ),
                    suggested_action=f'Log {lead_skill} today',
                    character_state=CharacterState.ENCOURAGING,
                    provider_name=self.name,
                )
            return ProviderReply(
                content='Nice—keep the bar low and clear. Add one small skill or jot a short reflection to mark today.',
                suggested_action='Go to Today',
                character_state=CharacterState.ENCOURAGING,
                provider_name=self.name,
            )

        streak_hint = (
            f' You have shown up on {context.recent_practice_days} of the last 7 days.'
            if context.recent_practice_days > 0
            else ''
        )
        if lead_skill:
            return ProviderReply(
                content=(
                    f'Thanks for saying that out loud.{streak_hint} '
                    f'Let’s pick one small, doable step: 5 minutes with {lead_skill} or one short field note.'
                ),
                suggested_action=f'Log 5 minutes of {lead_skill}',
                character_state=CharacterState.ENCOURAGING,
                provider_name=self.name,
            )

        return ProviderReply(
            content=(
                f"Thanks for checking in.{streak_hint} You don't need a grand session—record a short practice or one honest sentence in today's field note."
            ),
            suggested_action='Write today’s field note',
            character_state=CharacterState.ENCOURAGING,
            provider_name=self.name,
        )


class OpenAICompanionProvider:
    name = 'openai'

    def __init__(self, api_key: str, model: str = 'gpt-4o-mini') -> None:
        self.api_key = api_key
        self.model = model
        self._fallback = RuleBasedCompanionProvider()

    def generate_reply(
        self,
        *,
        user_message: str,
        context: CompanionPromptContext,
    ) -> ProviderReply:
        payload = {
            'model': self.model,
            'response_format': {'type': 'json_object'},
            'max_tokens': 160,
            'temperature': 0.5,
            'messages': [
                {'role': 'system', 'content': _build_system_instruction(context)},
                {'role': 'user', 'content': user_message[:500]},
            ],
        }
        req = urllib.request.Request(
            'https://api.openai.com/v1/chat/completions',
            data=json.dumps(payload).encode('utf-8'),
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {self.api_key}',
            },
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode('utf-8'))
            raw = data['choices'][0]['message']['content']
            parsed = json.loads(raw)
            return ProviderReply(
                content=sanitize_companion_reply(parsed.get('content', '')),
                suggested_action=(parsed.get('suggested_action') or 'Open today’s field note')[:160],
                character_state=CharacterState.ENCOURAGING,
                provider_name=self.name,
            )
        except (urllib.error.URLError, KeyError, IndexError, ValueError, TimeoutError):
            return self._fallback.generate_reply(
                user_message=user_message,
                context=context,
            )


class GeminiCompanionProvider:
    name = 'gemini'

    def __init__(self, api_key: str, model: str = 'gemini-2.5-flash') -> None:
        self.api_key = api_key
        self.model = model
        self._fallback = RuleBasedCompanionProvider()

    def generate_reply(
        self,
        *,
        user_message: str,
        context: CompanionPromptContext,
    ) -> ProviderReply:
        url = (
            f'https://generativelanguage.googleapis.com/v1beta/models/{self.model}'
            f':generateContent?key={self.api_key}'
        )
        payload = {
            'contents': [
                {
                    'role': 'user',
                    'parts': [
                        {
                            'text': (
                                _build_system_instruction(context)
                                + '\nUser message: '
                                + user_message[:500]
                            )
                        }
                    ],
                }
            ],
            'generationConfig': {
                'responseMimeType': 'application/json',
                'maxOutputTokens': 160,
                'temperature': 0.5,
            },
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json'},
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode('utf-8'))
            raw = data['candidates'][0]['content']['parts'][0]['text']
            parsed = json.loads(raw)
            return ProviderReply(
                content=sanitize_companion_reply(parsed.get('content', '')),
                suggested_action=(parsed.get('suggested_action') or 'Open today’s field note')[:160],
                character_state=CharacterState.ENCOURAGING,
                provider_name=self.name,
            )
        except (urllib.error.URLError, KeyError, IndexError, ValueError, TimeoutError):
            return self._fallback.generate_reply(
                user_message=user_message,
                context=context,
            )


def get_llm_provider(*, allow_external_ai: bool) -> CompanionLLMProvider:
    """Select configured server-side AI provider, or rule-based offline fallback."""
    if not allow_external_ai:
        return RuleBasedCompanionProvider()

    preferred = os.environ.get('COMPANION_AI_PROVIDER', '').strip().lower()
    openai_key = os.environ.get('OPENAI_API_KEY', '').strip()
    gemini_key = os.environ.get('GEMINI_API_KEY', '').strip()

    if preferred == 'openai' and openai_key:
        return OpenAICompanionProvider(
            openai_key,
            model=os.environ.get('COMPANION_OPENAI_MODEL', 'gpt-4o-mini'),
        )
    if preferred == 'gemini' and gemini_key:
        return GeminiCompanionProvider(
            gemini_key,
            model=os.environ.get('COMPANION_GEMINI_MODEL', 'gemini-2.5-flash'),
        )
    if openai_key and not preferred:
        return OpenAICompanionProvider(openai_key)
    if gemini_key and not preferred:
        return GeminiCompanionProvider(gemini_key)

    return RuleBasedCompanionProvider()
