from dataclasses import dataclass
from datetime import date, timedelta

from django.db import IntegrityError, transaction

from accounts.models import CompletionRule, Profile
from accounts.services import get_server_today
from reflections.models import DailyReflection
from skills.models import Skill

from .models import SkillEntry


class DateLockedError(Exception):
    """Raised when attempting to write to a past or future local date."""


class ArchivedSkillError(Exception):
    """Raised when attempting to log practice for an archived skill."""


class DuplicateEntryError(Exception):
    """Raised when a practice record already exists for (user, skill, date)."""


@dataclass(frozen=True)
class WeekDayCell:
    local_date: date
    is_today: bool
    is_future: bool
    entry: SkillEntry | None

    @property
    def is_logged(self) -> bool:
        return self.entry is not None


@dataclass(frozen=True)
class WeeklySkillSummary:
    week_start: date
    week_end: date
    total_minutes: int
    practice_days: int
    average_rating: float | None
    days: list[WeekDayCell]


@dataclass(frozen=True)
class DayCompletionStatus:
    local_date: date
    has_skill_entry: bool
    has_reflection: bool
    is_complete: bool
    rule: str


def assert_writable_today(profile: Profile, target_date: date) -> date:
    """Enforce strict server-side date locking: only today is writable."""
    today = get_server_today(profile).local_date
    if target_date < today:
        raise DateLockedError(
            'This page is part of your history. You can revisit it, but not rewrite it.'
        )
    if target_date > today:
        raise DateLockedError('Not yet. This day is still ahead.')
    return today


def create_today_skill_entry(
    user,
    profile: Profile,
    skill: Skill,
    *,
    minutes: int,
    rating: int,
    note: str = '',
    target_date: date | None = None,
) -> SkillEntry:
    """Create today's practice record for one skill, rejecting duplicates or locked dates."""
    if skill.user_id != user.id:
        raise PermissionError('Skill does not belong to this user.')
    if skill.is_archived:
        raise ArchivedSkillError(
            'This skill is archived. Reactivate it before logging practice.'
        )

    today = get_server_today(profile).local_date
    if target_date is not None:
        assert_writable_today(profile, target_date)

    if SkillEntry.objects.filter(
        user=user, skill=skill, local_date=today
    ).exists():
        raise DuplicateEntryError('Already logged today for this skill.')

    entry = SkillEntry(
        user=user,
        skill=skill,
        local_date=today,
        minutes=minutes,
        rating=rating,
        note=note,
    )
    entry.full_clean()

    try:
        with transaction.atomic():
            entry.save()
    except IntegrityError as exc:
        raise DuplicateEntryError('Already logged today for this skill.') from exc

    return entry


def update_today_skill_entry(
    user,
    profile: Profile,
    entry: SkillEntry,
    *,
    minutes: int,
    rating: int,
    note: str = '',
) -> SkillEntry:
    """Update an existing practice record only if its local_date is today."""
    if entry.user_id != user.id:
        raise PermissionError('Entry does not belong to this user.')

    assert_writable_today(profile, entry.local_date)
    entry.minutes = minutes
    entry.rating = rating
    entry.note = note
    entry.full_clean()
    entry.save()
    return entry


def week_bounds(reference_date: date, week_start_day: int) -> tuple[date, date]:
    """Return (start_date, end_date) for the 7-day week containing reference_date."""
    if week_start_day == 0:
        offset = (reference_date.weekday() + 1) % 7
    else:
        offset = reference_date.weekday()
    start = reference_date - timedelta(days=offset)
    return start, start + timedelta(days=6)


def get_skill_weekly_summary(
    user,
    profile: Profile,
    skill: Skill,
    *,
    reference_date: date | None = None,
) -> WeeklySkillSummary:
    """Aggregate weekly minutes, practice days, and non-zero-padded average rating."""
    today = get_server_today(profile).local_date
    ref = reference_date or today
    start, end = week_bounds(ref, profile.week_start_day)

    entries = list(
        SkillEntry.objects.filter(
            user=user,
            skill=skill,
            local_date__gte=start,
            local_date__lte=end,
        ).order_by('local_date')
    )
    by_date = {entry.local_date: entry for entry in entries}

    days: list[WeekDayCell] = []
    for i in range(7):
        d = start + timedelta(days=i)
        days.append(
            WeekDayCell(
                local_date=d,
                is_today=(d == today),
                is_future=(d > today),
                entry=by_date.get(d),
            )
        )

    total_minutes = sum(e.minutes for e in entries)
    practice_days = len(entries)
    # Missing days must NOT be treated as a zero rating (PRD FR-06).
    avg_rating = (
        round(sum(e.rating for e in entries) / practice_days, 1)
        if practice_days > 0
        else None
    )

    return WeeklySkillSummary(
        week_start=start,
        week_end=end,
        total_minutes=total_minutes,
        practice_days=practice_days,
        average_rating=avg_rating,
        days=days,
    )


def get_day_completion_status(
    user,
    profile: Profile,
    *,
    target_date: date | None = None,
) -> DayCompletionStatus:
    """Compute day completion consistently using profile.completion_rule."""
    day = target_date or get_server_today(profile).local_date
    has_skill = SkillEntry.objects.filter(user=user, local_date=day).exists()
    has_reflection = DailyReflection.objects.filter(
        user=user, local_date=day
    ).exists()

    if profile.completion_rule == CompletionRule.SKILL_ONLY:
        is_complete = has_skill
    elif profile.completion_rule == CompletionRule.SKILL_AND_REFLECTION:
        is_complete = has_skill and has_reflection
    else:
        is_complete = has_skill or has_reflection

    return DayCompletionStatus(
        local_date=day,
        has_skill_entry=has_skill,
        has_reflection=has_reflection,
        is_complete=is_complete,
        rule=profile.completion_rule,
    )
