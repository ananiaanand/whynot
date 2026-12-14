import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q


class BaselineStatus(models.TextChoices):
    UNDATED = 'undated', 'Undated baseline'
    DATED = 'dated', 'Dated baseline'


class JourneyBaseline(models.Model):
    """Imported historical baseline metadata separate from daily logs (PRD FR-07)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='journey_baseline',
    )
    start_date = models.DateField(null=True, blank=True)
    active_anchor_date = models.DateField()
    completed_days = models.PositiveIntegerField(default=488)
    total_days = models.PositiveIntegerField(default=1509)
    source = models.CharField(max_length=64, default='initial_baseline')
    status = models.CharField(
        max_length=24,
        choices=BaselineStatus.choices,
        default=BaselineStatus.UNDATED,
    )
    imported_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(total_days__gte=1),
                name='journey_total_days_positive',
            ),
            models.CheckConstraint(
                condition=Q(completed_days__lte=F('total_days')),
                name='journey_completed_lte_total',
            ),
        ]

    def clean(self) -> None:
        super().clean()
        if self.completed_days > self.total_days:
            raise ValidationError(
                'Completed baseline days cannot exceed total journey days.'
            )

    def __str__(self) -> str:
        return f'JourneyBaseline({self.user_id}, {self.completed_days}/{self.total_days}, {self.status})'
