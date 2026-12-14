import uuid
from zoneinfo import available_timezones

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

VALID_TIMEZONES = available_timezones()


def validate_iana_timezone(value: str) -> None:
    """Validate against the system IANA timezone database."""
    if not value or value not in VALID_TIMEZONES:
        raise ValidationError(f'"{value}" is not a valid IANA timezone.')


class CompletionRule(models.TextChoices):
    SKILL_OR_REFLECTION = (
        'skill_or_reflection',
        'Skill entry or reflection',
    )
    SKILL_ONLY = (
        'skill_only',
        'Skill entry only',
    )
    SKILL_AND_REFLECTION = (
        'skill_and_reflection',
        'Both skill entry and reflection',
    )


class Profile(models.Model):
    """Per-user ledger preferences and IANA timezone configuration (PRD FR-01)."""

    WEEK_START_CHOICES = [
        (1, 'Monday'),
        (0, 'Sunday'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    display_name = models.CharField(max_length=80, blank=True, default='')
    timezone = models.CharField(
        max_length=64,
        default='UTC',
        validators=[validate_iana_timezone],
    )
    timezone_confirmed = models.BooleanField(default=False)
    completion_rule = models.CharField(
        max_length=32,
        choices=CompletionRule.choices,
        default=CompletionRule.SKILL_OR_REFLECTION,
    )
    week_start_day = models.PositiveSmallIntegerField(
        choices=WEEK_START_CHOICES,
        default=1,
    )
    reduced_motion_override = models.BooleanField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def clean(self) -> None:
        super().clean()
        self.display_name = self.display_name.strip()
        self.timezone = self.timezone.strip()
        validate_iana_timezone(self.timezone)

    def __str__(self) -> str:
        return f'Profile({self.user_id}, {self.timezone})'
