import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class DailyReflection(models.Model):
    """One daily reflection per user per local calendar date (PRD FR-04)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='daily_reflections',
    )
    local_date = models.DateField()
    body = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-local_date', '-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'local_date'],
                name='uniq_daily_reflection_user_date',
            ),
        ]
        indexes = [
            models.Index(fields=['user', 'local_date']),
        ]

    def clean(self) -> None:
        super().clean()
        self.body = self.body.strip()
        if not self.body:
            raise ValidationError(
                {'body': 'Write a short field note before saving.'}
            )

    def __str__(self) -> str:
        return f'Reflection({self.user_id}, {self.local_date})'
