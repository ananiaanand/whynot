import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class SkillIcon(models.TextChoices):
    SPARK = 'spark', 'Spark'
    BOOK = 'book', 'Book'
    CODE = 'code', 'Code'
    MUSIC = 'music', 'Music'
    PEN = 'pen', 'Pen'
    COMPASS = 'compass', 'Compass'
    LEAF = 'leaf', 'Leaf'
    GRID = 'grid', 'Grid'


class SkillAccent(models.TextChoices):
    ORANGE = 'orange', 'Signal orange'
    SOFT_ORANGE = 'soft_orange', 'Warm apricot'
    INK = 'ink', 'Ink black'
    SUCCESS_DARK = 'success_dark', 'Forest ink'


class Skill(models.Model):
    """A user-tracked personal development skill (PRD FR-02)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='skills',
    )
    name = models.CharField(max_length=80)
    description = models.TextField(blank=True, default='')
    category = models.CharField(max_length=50, blank=True, default='')
    icon = models.CharField(
        max_length=24,
        choices=SkillIcon.choices,
        default=SkillIcon.SPARK,
    )
    accent_color = models.CharField(
        max_length=16,
        choices=SkillAccent.choices,
        default=SkillAccent.ORANGE,
    )
    is_archived = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['is_archived', '-created_at']
        indexes = [
            models.Index(fields=['user', 'is_archived']),
            models.Index(fields=['user', 'name']),
        ]

    def clean(self) -> None:
        super().clean()
        self.name = self.name.strip()
        self.category = self.category.strip()
        self.description = self.description.strip()
        if not self.name:
            raise ValidationError({'name': 'Skill name cannot be blank.'})

    @property
    def status_label(self) -> str:
        return 'Archived' if self.is_archived else "Add today's practice"

    def __str__(self) -> str:
        state = 'archived' if self.is_archived else 'active'
        return f'{self.name} ({state})'
