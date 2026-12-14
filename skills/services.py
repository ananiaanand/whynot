from dataclasses import dataclass

from django.db.models import QuerySet
from django.shortcuts import get_object_or_404
from django.utils import timezone

from .models import Skill, SkillAccent, SkillIcon


@dataclass(frozen=True)
class SkillGroups:
    active: QuerySet[Skill]
    archived: QuerySet[Skill]


def list_skills_for_user(user) -> SkillGroups:
    """Return active and archived skills strictly scoped to the owning user."""
    base = Skill.objects.filter(user=user)
    return SkillGroups(
        active=base.filter(is_archived=False).order_by('created_at', 'name'),
        archived=base.filter(is_archived=True).order_by('-archived_at', 'name'),
    )


def get_user_skill(user, skill_id) -> Skill:
    """Fetch a skill only if it belongs to the authenticated user (prevents IDOR)."""
    return get_object_or_404(Skill, id=skill_id, user=user)


def create_skill(
    user,
    *,
    name: str,
    description: str = '',
    category: str = '',
    icon: str = SkillIcon.SPARK,
    accent_color: str = SkillAccent.ORANGE,
) -> Skill:
    skill = Skill(
        user=user,
        name=name,
        description=description,
        category=category,
        icon=icon,
        accent_color=accent_color,
    )
    skill.full_clean()
    skill.save()
    return skill


def update_skill(
    skill: Skill,
    *,
    name: str,
    description: str = '',
    category: str = '',
    icon: str = SkillIcon.SPARK,
    accent_color: str = SkillAccent.ORANGE,
) -> Skill:
    skill.name = name
    skill.description = description
    skill.category = category
    skill.icon = icon
    skill.accent_color = accent_color
    skill.full_clean()
    skill.save()
    return skill


def archive_skill(skill: Skill) -> Skill:
    """Archive a skill while preserving all historical practice records."""
    if not skill.is_archived:
        skill.is_archived = True
        skill.archived_at = timezone.now()
        skill.save(update_fields=['is_archived', 'archived_at', 'updated_at'])
    return skill


def reactivate_skill(skill: Skill) -> Skill:
    """Return an archived skill to the active list."""
    if skill.is_archived:
        skill.is_archived = False
        skill.archived_at = None
        skill.save(update_fields=['is_archived', 'archived_at', 'updated_at'])
    return skill
