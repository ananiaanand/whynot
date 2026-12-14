import calendar as py_calendar
from collections import defaultdict
from dataclasses import dataclass
from datetime import date

from accounts.models import CompletionRule, Profile
from accounts.services import get_server_today
from daily_log.models import SkillEntry
from daily_log.services import DayCompletionStatus, get_day_completion_status
from reflections.models import DailyReflection
from skills.models import Skill


@dataclass(frozen=True)
class CalendarDaySummary:
    local_date: date
    in_current_month: bool
    relation: str  # 'past' | 'today' | 'future'
    practice_count: int
    total_minutes: int
    has_reflection: bool
    is_complete: bool
    is_selected: bool

    @property
    def has_practice(self) -> bool:
        return self.practice_count > 0

    @property
    def aria_label(self) -> str:
        date_str = self.local_date.strftime('%A, %d %B %Y')
        if self.relation == 'future':
            return f'{date_str} — upcoming, locked'
        parts = []
        if self.relation == 'today':
            parts.append('Today')
        else:
            parts.append('Past, read-only')
        if self.practice_count:
            parts.append(
                f'{self.practice_count} practice {"entry" if self.practice_count == 1 else "entries"} ({self.total_minutes} min)'
            )
        if self.has_reflection:
            parts.append('reflection saved')
        if not self.practice_count and not self.has_reflection:
            parts.append('no entries')
        return f'{date_str} — {", ".join(parts)}'


@dataclass(frozen=True)
class CalendarMonthData:
    year: int
    month: int
    month_label: str
    prev_year: int
    prev_month: int
    next_year: int
    next_month: int
    weekday_headers: list[str]
    weeks: list[list[CalendarDaySummary]]
    month_days: list[CalendarDaySummary]
    active_days_count: int
    total_month_minutes: int
    reflection_days_count: int


@dataclass(frozen=True)
class SelectedDayDetail:
    local_date: date
    relation: str  # 'past' | 'today' | 'future'
    entries: list[SkillEntry]
    reflection: DailyReflection | None
    completion: DayCompletionStatus
    unlogged_active_skills: list[Skill]
    locked_message: str | None


def _month_shift(year: int, month: int, delta: int) -> tuple[int, int]:
    total = year * 12 + (month - 1) + delta
    new_year, zero_month = divmod(total, 12)
    return new_year, zero_month + 1


def _is_day_complete(
    completion_rule: str,
    has_practice: bool,
    has_reflection: bool,
) -> bool:
    if completion_rule == CompletionRule.SKILL_ONLY:
        return has_practice
    if completion_rule == CompletionRule.SKILL_AND_REFLECTION:
        return has_practice and has_reflection
    return has_practice or has_reflection


def build_month_calendar(
    user,
    profile: Profile,
    *,
    year: int,
    month: int,
    selected_date: date,
) -> CalendarMonthData:
    """Build a 7-column month grid and accessible day list for (year, month)."""
    today = get_server_today(profile).local_date
    first_weekday = 0 if profile.week_start_day == 1 else 6
    cal = py_calendar.Calendar(firstweekday=first_weekday)
    raw_weeks = cal.monthdatescalendar(year, month)

    grid_start = raw_weeks[0][0]
    grid_end = raw_weeks[-1][-1]

    entries_by_date: dict[date, list[SkillEntry]] = defaultdict(list)
    for entry in SkillEntry.objects.filter(
        user=user,
        local_date__gte=grid_start,
        local_date__lte=grid_end,
    ):
        entries_by_date[entry.local_date].append(entry)

    reflection_dates = set(
        DailyReflection.objects.filter(
            user=user,
            local_date__gte=grid_start,
            local_date__lte=grid_end,
        ).values_list('local_date', flat=True)
    )

    weekday_headers = (
        ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        if first_weekday == 0
        else ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
    )

    weeks: list[list[CalendarDaySummary]] = []
    month_days: list[CalendarDaySummary] = []
    active_days_count = 0
    total_month_minutes = 0
    reflection_days_count = 0

    for week in raw_weeks:
        week_cells: list[CalendarDaySummary] = []
        for day_date in week:
            day_entries = entries_by_date.get(day_date, [])
            practice_count = len(day_entries)
            day_minutes = sum(e.minutes for e in day_entries)
            has_reflection = day_date in reflection_dates
            in_month = day_date.month == month and day_date.year == year
            relation = (
                'today'
                if day_date == today
                else ('past' if day_date < today else 'future')
            )
            is_complete = _is_day_complete(
                profile.completion_rule,
                practice_count > 0,
                has_reflection,
            )

            summary = CalendarDaySummary(
                local_date=day_date,
                in_current_month=in_month,
                relation=relation,
                practice_count=practice_count,
                total_minutes=day_minutes,
                has_reflection=has_reflection,
                is_complete=is_complete,
                is_selected=(day_date == selected_date),
            )
            week_cells.append(summary)

            if in_month:
                month_days.append(summary)
                if practice_count > 0:
                    active_days_count += 1
                    total_month_minutes += day_minutes
                if has_reflection:
                    reflection_days_count += 1

        weeks.append(week_cells)

    prev_year, prev_month = _month_shift(year, month, -1)
    next_year, next_month = _month_shift(year, month, 1)

    return CalendarMonthData(
        year=year,
        month=month,
        month_label=date(year, month, 1).strftime('%B %Y'),
        prev_year=prev_year,
        prev_month=prev_month,
        next_year=next_year,
        next_month=next_month,
        weekday_headers=weekday_headers,
        weeks=weeks,
        month_days=month_days,
        active_days_count=active_days_count,
        total_month_minutes=total_month_minutes,
        reflection_days_count=reflection_days_count,
    )


def get_selected_day_detail(
    user,
    profile: Profile,
    *,
    selected_date: date,
) -> SelectedDayDetail:
    """Return strict date-permissioned details for the selected calendar date."""
    today = get_server_today(profile).local_date
    completion = get_day_completion_status(
        user, profile, target_date=selected_date
    )

    if selected_date > today:
        return SelectedDayDetail(
            local_date=selected_date,
            relation='future',
            entries=[],
            reflection=None,
            completion=completion,
            unlogged_active_skills=[],
            locked_message='Not yet. This day is still ahead.',
        )

    entries = list(
        SkillEntry.objects.filter(
            user=user,
            local_date=selected_date,
        )
        .select_related('skill')
        .order_by('skill__name')
    )
    reflection = DailyReflection.objects.filter(
        user=user,
        local_date=selected_date,
    ).first()

    if selected_date < today:
        return SelectedDayDetail(
            local_date=selected_date,
            relation='past',
            entries=entries,
            reflection=reflection,
            completion=completion,
            unlogged_active_skills=[],
            locked_message=(
                'This page is part of your history. You can revisit it, but not rewrite it.'
            ),
        )

    logged_skill_ids = {entry.skill_id for entry in entries}
    unlogged_active_skills = list(
        Skill.objects.filter(user=user, is_archived=False)
        .exclude(id__in=logged_skill_ids)
        .order_by('created_at', 'name')
    )
    return SelectedDayDetail(
        local_date=selected_date,
        relation='today',
        entries=entries,
        reflection=reflection,
        completion=completion,
        unlogged_active_skills=unlogged_active_skills,
        locked_message=None,
    )
