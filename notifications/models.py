import datetime
import uuid

from django.conf import settings
from django.db import models


class NotificationKind(models.TextChoices):
    MORNING = 'morning', 'Morning message'
    EVENING = 'evening', 'Evening encouragement'
    CHECKIN_2200 = 'checkin_2200', '22:00 check-in'
    COMPANION_2230 = 'companion_2230', '22:30 companion prompt'


class NotificationStatus(models.TextChoices):
    SCHEDULED = 'scheduled', 'Scheduled'
    DELIVERED = 'delivered', 'Delivered'
    SUPPRESSED = 'suppressed', 'Suppressed (already updated)'
    ACKNOWLEDGED = 'acknowledged', 'Acknowledged'
    DISMISSED = 'dismissed', 'Dismissed'


class NotificationPreference(models.Model):
    """Per-user reminder schedule and quiet-hours configuration (PRD FR-08)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notification_preferences',
    )
    notifications_enabled = models.BooleanField(default=True)
    morning_enabled = models.BooleanField(default=True)
    morning_time = models.TimeField(default=datetime.time(7, 50))
    evening_enabled = models.BooleanField(default=True)
    evening_time = models.TimeField(default=datetime.time(18, 0))
    checkin_enabled = models.BooleanField(default=True)
    checkin_time = models.TimeField(default=datetime.time(22, 0))
    companion_enabled = models.BooleanField(default=True)
    companion_time = models.TimeField(default=datetime.time(22, 30))
    quiet_hours_enabled = models.BooleanField(default=False)
    quiet_start = models.TimeField(default=datetime.time(23, 0))
    quiet_end = models.TimeField(default=datetime.time(7, 0))
    browser_notifications_enabled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f'NotificationPreference({self.user_id})'


class NotificationEvent(models.Model):
    """Deduplicated reminder delivery and acknowledgement audit log (PRD §7)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notification_events',
    )
    local_date = models.DateField()
    kind = models.CharField(
        max_length=24,
        choices=NotificationKind.choices,
    )
    status = models.CharField(
        max_length=24,
        choices=NotificationStatus.choices,
        default=NotificationStatus.DELIVERED,
    )
    message_body = models.TextField()
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-local_date', '-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'local_date', 'kind'],
                name='uniq_notification_event_user_date_kind',
            ),
        ]
        indexes = [
            models.Index(fields=['user', 'local_date', 'status']),
        ]

    def __str__(self) -> str:
        return f'NotificationEvent({self.user_id}, {self.local_date}, {self.kind}, {self.status})'
