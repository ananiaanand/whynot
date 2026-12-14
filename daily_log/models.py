import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class SkillEntry(models.Model):
    """One skill practice record per user, skill, and local date (PRD FR-03)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='skill_entries',
    )
    skill = models.ForeignKey(
        'skills.Skill',
        on_delete=models.CASCADE,
        related_name='entries',
    )
    local_date = models.DateField()
    minutes = models.PositiveIntegerField()
    rating = models.PositiveSmallIntegerField()
    note = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-local_date', '-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'skill', 'local_date'],
                name='uniq_skill_entry_user_skill_date',
            ),
            models.CheckConstraint(
                condition=Q(minutes__gte=0),
                name='skill_entry_minutes_non_negative',
            ),
            models.CheckConstraint(
                condition=Q(rating__gte=1) & Q(rating__lte=5),
                name='skill_entry_rating_1_to_5',
            ),
        ]
        indexes = [
            models.Index(fields=['user', 'local_date']),
            models.Index(fields=['user', 'skill', 'local_date']),
        ]

    def clean(self) -> None:
        super().clean()
        self.note = self.note.strip()
        if self.skill_id and self.user_id and self.skill.user_id != self.user_id:
            raise ValidationError('Skill does not belong to this user.')
        if self.minutes is None or self.minutes < 1:
            raise ValidationError(
                {'minutes': 'Record at least 1 minute to count as practice.'}
            )
        if self.rating is None or not (1 <= self.rating <= 5):
            raise ValidationError(
                {'rating': 'Self-rating must be between 1 and 5 stars.'}
            )

    def __str__(self) -> str:
        return f'{self.skill_id} on {self.local_date}: {self.minutes}m ({self.rating}/5)'
