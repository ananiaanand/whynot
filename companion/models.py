import uuid

from django.conf import settings
from django.db import models


class CharacterState(models.TextChoices):
    IDLE = 'idle', 'Idle'
    GREETING = 'greeting', 'Greeting'
    LISTENING = 'listening', 'Listening'
    THINKING = 'thinking', 'Thinking'
    ENCOURAGING = 'encouraging', 'Encouraging'
    DISMISSED = 'dismissed', 'Dismissed'


class MessageRole(models.TextChoices):
    COMPANION = 'companion', 'Companion'
    USER = 'user', 'User'


class CompanionPreference(models.Model):
    """User privacy, mute, snooze, and companion controls (PRD FR-09, AGENT §5)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='companion_preferences',
    )
    companion_enabled = models.BooleanField(default=True)
    is_muted = models.BooleanField(default=False)
    snoozed_until = models.DateTimeField(null=True, blank=True)
    share_journal_context = models.BooleanField(default=False)
    ai_personalization_enabled = models.BooleanField(default=True)
    allow_external_ai = models.BooleanField(default=False)
    voice_enabled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f'CompanionPreference({self.user_id}, enabled={self.companion_enabled})'


class CompanionConversation(models.Model):
    """Per-day companion conversation thread (PRD §7)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='companion_conversations',
    )
    local_date = models.DateField()
    character_state = models.CharField(
        max_length=24,
        choices=CharacterState.choices,
        default=CharacterState.GREETING,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-local_date', '-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'local_date'],
                name='uniq_companion_conversation_user_date',
            ),
        ]

    def __str__(self) -> str:
        return f'CompanionConversation({self.user_id}, {self.local_date})'


class CompanionMessage(models.Model):
    """Message inside a companion conversation (PRD §7)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(
        CompanionConversation,
        on_delete=models.CASCADE,
        related_name='messages',
    )
    role = models.CharField(
        max_length=16,
        choices=MessageRole.choices,
    )
    content = models.TextField()
    suggested_action = models.CharField(max_length=160, blank=True, default='')
    flagged_inappropriate = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self) -> str:
        return f'CompanionMessage({self.role}, {self.created_at})'
