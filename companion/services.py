from datetime import timedelta

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from accounts.models import Profile
from accounts.services import get_server_today
from daily_log.models import SkillEntry
from daily_log.services import get_day_completion_status
from reflections.models import DailyReflection
from skills.models import Skill

from .models import (
    CharacterState,
    CompanionConversation,
    CompanionMessage,
    CompanionPreference,
    MessageRole,
)
from .providers import (
    CompanionPromptContext,
    RuleBasedCompanionProvider,
    get_llm_provider,
    sanitize_companion_reply,
)

RATE_LIMIT_PER_MINUTE = 15


class RateLimitExceededError(Exception):
    """Raised when user exceeds the per-minute companion message rate limit."""


def get_or_create_companion_preferences(user) -> CompanionPreference:
    prefs, _ = CompanionPreference.objects.get_or_create(user=user)
    return prefs


def is_companion_eligible_for_prompt(
    user,
    profile: Profile,
    prefs: CompanionPreference | None = None,
) -> bool:
    """PRD §13.3: 22:30 companion applies only if enabled, unmuted/unsnoozed, and today incomplete."""
    prefs = prefs or get_or_create_companion_preferences(user)
    if not prefs.companion_enabled or prefs.is_muted:
        return False
    if prefs.snoozed_until and prefs.snoozed_until > timezone.now():
        return False
    today = get_server_today(profile).local_date
    return not get_day_completion_status(user, profile, target_date=today).is_complete


def build_minimal_context(
    user,
    profile: Profile,
    prefs: CompanionPreference,
) -> CompanionPromptContext:
    today = get_server_today(profile).local_date
    completion = get_day_completion_status(user, profile, target_date=today)

    skill_names: list[str] = []
    recent_practice_days = 0
    display_name = ''

    if prefs.ai_personalization_enabled:
        display_name = (profile.display_name or '').strip()
        skill_names = list(
            Skill.objects.filter(user=user, is_archived=False)
            .order_by('created_at')
            .values_list('name', flat=True)[:5]
        )
        seven_days_ago = today - timedelta(days=6)
        recent_practice_days = (
            SkillEntry.objects.filter(
                user=user,
                local_date__gte=seven_days_ago,
                local_date__lte=today,
            )
            .values('local_date')
            .distinct()
            .count()
        )

    excerpt = None
    if prefs.share_journal_context:
        reflection = DailyReflection.objects.filter(
            user=user, local_date=today
        ).first()
        if reflection:
            excerpt = reflection.body[:240]

    return CompanionPromptContext(
        has_update_today=completion.is_complete,
        display_name=display_name,
        active_skill_names=skill_names,
        recent_practice_days=recent_practice_days,
        today_reflection_excerpt=excerpt,
    )


def _enforce_rate_limit(user) -> None:
    cutoff = timezone.now() - timedelta(minutes=1)
    recent_count = CompanionMessage.objects.filter(
        conversation__user=user,
        role=MessageRole.USER,
        created_at__gte=cutoff,
    ).count()
    if recent_count >= RATE_LIMIT_PER_MINUTE:
        raise RateLimitExceededError(
            'Pause for a moment — too many messages in one minute.'
        )


def generate_companion_reply(
    user_text: str,
    context: CompanionPromptContext,
    *,
    allow_external_ai: bool = False,
) -> tuple[str, str, str]:
    provider = get_llm_provider(allow_external_ai=allow_external_ai)
    reply = provider.generate_reply(user_message=user_text, context=context)
    return (
        sanitize_companion_reply(reply.content),
        reply.suggested_action,
        reply.character_state,
    )


def get_or_create_today_conversation(
    user,
    profile: Profile,
) -> CompanionConversation:
    today = get_server_today(profile).local_date
    prefs = get_or_create_companion_preferences(user)
    context = build_minimal_context(user, profile, prefs)

    with transaction.atomic():
        conv, created = CompanionConversation.objects.get_or_create(
            user=user,
            local_date=today,
            defaults={'character_state': CharacterState.GREETING},
        )
        if created or not conv.messages.exists():
            if context.has_update_today:
                opening = (
                    "Today already has a mark in the record. Want to add a quiet reflection or wrap up for the night?"
                )
                action = 'Open today’s field note'
                state = CharacterState.ENCOURAGING
            else:
                opening = (
                    "Hey, pause a second. What got in the way today? Let's choose one small next step."
                )
                action = (
                    f'Log 5 minutes of {context.active_skill_names[0]}'
                    if context.active_skill_names
                    else 'Write today’s field note'
                )
                state = CharacterState.GREETING
            CompanionMessage.objects.create(
                conversation=conv,
                role=MessageRole.COMPANION,
                content=opening,
                suggested_action=action,
            )
            conv.character_state = state
            conv.save(update_fields=['character_state', 'updated_at'])

    return conv


def post_user_message_and_reply(
    user,
    profile: Profile,
    *,
    content: str,
) -> tuple[CompanionMessage, CompanionMessage]:
    trimmed = (content or '').strip()
    if not trimmed:
        raise ValueError('Write a short message first.')

    _enforce_rate_limit(user)
    prefs = get_or_create_companion_preferences(user)
    conv = get_or_create_today_conversation(user, profile)
    context = build_minimal_context(user, profile, prefs)

    provider = get_llm_provider(allow_external_ai=prefs.allow_external_ai)
    reply = provider.generate_reply(user_message=trimmed, context=context)
    safe_content = sanitize_companion_reply(reply.content)

    with transaction.atomic():
        user_msg = CompanionMessage.objects.create(
            conversation=conv,
            role=MessageRole.USER,
            content=trimmed,
        )
        bot_msg = CompanionMessage.objects.create(
            conversation=conv,
            role=MessageRole.COMPANION,
            content=safe_content,
            suggested_action=reply.suggested_action,
        )
        conv.character_state = reply.character_state
        conv.save(update_fields=['character_state', 'updated_at'])

    return user_msg, bot_msg


def snooze_companion(user, profile: Profile, minutes: int = 30) -> CompanionPreference:
    prefs = get_or_create_companion_preferences(user)
    prefs.snoozed_until = timezone.now() + timedelta(minutes=minutes)
    prefs.save(update_fields=['snoozed_until', 'updated_at'])
    conv = CompanionConversation.objects.filter(
        user=user, local_date=get_server_today(profile).local_date
    ).first()
    if conv:
        conv.character_state = CharacterState.DISMISSED
        conv.save(update_fields=['character_state', 'updated_at'])
    return prefs


def toggle_mute_companion(user, *, muted: bool) -> CompanionPreference:
    prefs = get_or_create_companion_preferences(user)
    prefs.is_muted = muted
    prefs.save(update_fields=['is_muted', 'updated_at'])
    return prefs


def toggle_companion_enabled(user, *, enabled: bool) -> CompanionPreference:
    prefs = get_or_create_companion_preferences(user)
    prefs.companion_enabled = enabled
    prefs.save(update_fields=['companion_enabled', 'updated_at'])
    return prefs


def flag_companion_message(user, message_id) -> CompanionMessage:
    msg = get_object_or_404(
        CompanionMessage,
        id=message_id,
        conversation__user=user,
        role=MessageRole.COMPANION,
    )
    msg.flagged_inappropriate = True
    msg.save(update_fields=['flagged_inappropriate'])
    return msg
