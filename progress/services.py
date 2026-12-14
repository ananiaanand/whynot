from dataclasses import dataclass
from datetime import date, timedelta

from accounts.models import CompletionRule, Profile
from accounts.services import get_server_today
from daily_log.models import SkillEntry
from reflections.models import DailyReflection

from .models import BaselineStatus, JourneyBaseline

COLUMNS_PER_BAND = 54


@dataclass(frozen=True)
class JourneyCell:
    index: int  # 1-based cell number (1 .. 1509)
    local_date: date | None
    state: str  # 'completed_baseline' | 'completed_live' | 'today_open' | 'today_completed' | 'upcoming' | 'missed'
    is_baseline: bool
    is_today: bool

    @property
    def is_completed(self) -> bool:
        return self.state in (
            'completed_baseline',
            'completed_live',
            'today_completed',
        )

    @property
    def aria_label(self) -> str:
        if self.is_baseline:
            if self.local_date:
                return (
                    f'Day {self.index} ({self.local_date.isoformat()}) — '
                    'Past completed (grey baseline, undated practice details)'
                )
            return f'Day {self.index} — Past completed (grey baseline, undated)'

        date_str = self.local_date.isoformat() if self.local_date else 'Unscheduled'
        if self.state == 'today_completed':
            return f'Day {self.index} ({date_str}) — Today, completed'
        if self.state == 'today_open':
            return f'Day {self.index} ({date_str}) — Today, upcoming/open'
        if self.state == 'completed_live':
            return f'Day {self.index} ({date_str}) — Completed'
        if self.state == 'missed':
            return f'Day {self.index} ({date_str}) — No update recorded'
        return f'Day {self.index} ({date_str}) — Upcoming'


@dataclass(frozen=True)
class JourneyColumn:
    month_label: str
    has_today: bool
    slots: list[JourneyCell | None]


@dataclass(frozen=True)
class MilestoneCallout:
    day_target: int
    title: str
    subtitle: str
    reached: bool


@dataclass(frozen=True)
class JourneyGridData:
    baseline: JourneyBaseline
    cells: list[JourneyCell]
    columns: list[JourneyColumn]
    bands: list[list[JourneyColumn]]
    weekday_rows: list[str]
    total_days: int
    baseline_days: int
    live_completed_days: int
    total_completed_days: int
    upcoming_days: int
    orange_days_count: int
    missed_days: int
    today_cell: JourneyCell | None
    date_range_label: str
    milestones: list[MilestoneCallout]
    preview_cells: list[JourneyCell]


def get_or_create_journey_baseline(user, profile: Profile) -> JourneyBaseline:
    today = get_server_today(profile).local_date
    baseline, _ = JourneyBaseline.objects.get_or_create(
        user=user,
        defaults={
            'active_anchor_date': today,
            'completed_days': 488,
            'total_days': 1509,
            'source': 'initial_baseline',
            'status': BaselineStatus.UNDATED,
        },
    )
    return baseline


def update_journey_start_date(
    baseline: JourneyBaseline,
    profile: Profile,
    start_date: date | None,
) -> JourneyBaseline:
    """Persist an explicit start_date (or revert to undated baseline)."""
    today = get_server_today(profile).local_date
    if start_date is None:
        baseline.start_date = None
        baseline.status = BaselineStatus.UNDATED
        if not baseline.active_anchor_date:
            baseline.active_anchor_date = today
    else:
        baseline.start_date = start_date
        baseline.status = BaselineStatus.DATED
        baseline.active_anchor_date = start_date + timedelta(
            days=baseline.completed_days
        )
    baseline.full_clean()
    baseline.save()
    return baseline


def _completed_dates_set(user, profile: Profile, min_date: date, max_date: date) -> set[date]:
    skill_dates = set(
        SkillEntry.objects.filter(
            user=user,
            local_date__gte=min_date,
            local_date__lte=max_date,
        ).values_list('local_date', flat=True)
    )
    reflection_dates = set(
        DailyReflection.objects.filter(
            user=user,
            local_date__gte=min_date,
            local_date__lte=max_date,
        ).values_list('local_date', flat=True)
    )
    if profile.completion_rule == CompletionRule.SKILL_ONLY:
        return skill_dates
    if profile.completion_rule == CompletionRule.SKILL_AND_REFLECTION:
        return skill_dates & reflection_dates
    return skill_dates | reflection_dates


def _weekday_row_index(target_date: date, week_start_day: int) -> int:
    if week_start_day == 0:
        return (target_date.weekday() + 1) % 7
    return target_date.weekday()


def build_journey_grid(user, profile: Profile) -> JourneyGridData:
    """Build 1,509 GitHub-style cells in 4 non-scrolling bands: past grey, upcoming orange."""
    baseline = get_or_create_journey_baseline(user, profile)
    today = get_server_today(profile).local_date

    total_days = baseline.total_days
    baseline_days = baseline.completed_days
    remaining_days = total_days - baseline_days
    forward_start = baseline.active_anchor_date
    forward_end = forward_start + timedelta(days=max(remaining_days - 1, 0))

    completed_live_dates = _completed_dates_set(
        user,
        profile,
        min(forward_start, today),
        max(forward_end, today),
    )

    cells: list[JourneyCell] = []
    live_completed_days = 0
    upcoming_days = 0
    missed_days = 0
    today_cell: JourneyCell | None = None

    for idx in range(total_days):
        day_number = idx + 1
        if idx < baseline_days:
            cell_date = (
                baseline.start_date + timedelta(days=idx)
                if baseline.start_date is not None
                else None
            )
            cells.append(
                JourneyCell(
                    index=day_number,
                    local_date=cell_date,
                    state='completed_baseline',
                    is_baseline=True,
                    is_today=False,
                )
            )
            continue

        offset = idx - baseline_days
        cell_date = forward_start + timedelta(days=offset)
        is_today = cell_date == today
        has_update = cell_date in completed_live_dates

        if is_today:
            state = 'today_completed' if has_update else 'today_open'
            if has_update:
                live_completed_days += 1
        elif cell_date > today:
            state = 'upcoming'
            upcoming_days += 1
        elif has_update:
            state = 'completed_live'
            live_completed_days += 1
        else:
            state = 'missed'
            missed_days += 1

        cell = JourneyCell(
            index=day_number,
            local_date=cell_date,
            state=state,
            is_baseline=False,
            is_today=is_today,
        )
        cells.append(cell)
        if is_today:
            today_cell = cell

    anchor_row = _weekday_row_index(forward_start, profile.week_start_day)
    leading_pad = (anchor_row - (baseline_days % 7)) % 7
    padded_slots: list[JourneyCell | None] = [None] * leading_pad + list(cells)
    while len(padded_slots) % 7 != 0:
        padded_slots.append(None)

    columns: list[JourneyColumn] = []
    last_month_tag = ''
    for col_start in range(0, len(padded_slots), 7):
        col_slots = padded_slots[col_start : col_start + 7]
        has_today = any(slot is not None and slot.is_today for slot in col_slots)

        month_label = ''
        dated_in_col = [s for s in col_slots if s is not None and s.local_date is not None]
        if dated_in_col:
            first_dated = dated_in_col[0].local_date
            if first_dated is not None:
                tag = first_dated.strftime('%b %y')
                if tag != last_month_tag and (
                    first_dated.day <= 7 or last_month_tag == ''
                ):
                    month_label = first_dated.strftime('%b')
                    last_month_tag = tag
        columns.append(
            JourneyColumn(
                month_label=month_label,
                has_today=has_today,
                slots=col_slots,
            )
        )

    # Split into 4 bands of COLUMNS_PER_BAND (54 columns each) so all 1,509 days fit in one view.
    bands: list[list[JourneyColumn]] = [
        columns[i : i + COLUMNS_PER_BAND]
        for i in range(0, len(columns), COLUMNS_PER_BAND)
    ]

    weekday_rows = (
        ['', 'Mon', '', 'Wed', '', 'Fri', '']
        if profile.week_start_day == 0
        else ['Mon', '', 'Wed', '', 'Fri', '', '']
    )

    total_completed_days = baseline_days + live_completed_days
    orange_days_count = upcoming_days + (
        1 if today_cell is not None and today_cell.state == 'today_open' else 0
    )

    if baseline.start_date is not None:
        end_date = baseline.start_date + timedelta(days=total_days - 1)
        date_range_label = (
            f'{baseline.start_date.strftime("%d %b %Y")} – '
            f'{end_date.strftime("%d %b %Y")}'
        )
    else:
        date_range_label = (
            f'{baseline_days:,} past grey · {orange_days_count:,} upcoming orange'
        )

    milestones = [
        MilestoneCallout(
            day_target=488,
            title='488 Days',
            subtitle='Past grey baseline',
            reached=total_completed_days >= 488,
        ),
        MilestoneCallout(
            day_target=750,
            title='750 Days',
            subtitle='Midway milestone',
            reached=total_completed_days >= 750,
        ),
        MilestoneCallout(
            day_target=1000,
            title='1,000 Days',
            subtitle='Four-digit record',
            reached=total_completed_days >= 1000,
        ),
        MilestoneCallout(
            day_target=1509,
            title='1,509 Days',
            subtitle='Full arc complete',
            reached=total_completed_days >= 1509,
        ),
    ]

    preview_start = max(0, baseline_days - 7)
    preview_cells = cells[preview_start : preview_start + 28]

    return JourneyGridData(
        baseline=baseline,
        cells=cells,
        columns=columns,
        bands=bands,
        weekday_rows=weekday_rows,
        total_days=total_days,
        baseline_days=baseline_days,
        live_completed_days=live_completed_days,
        total_completed_days=total_completed_days,
        upcoming_days=upcoming_days,
        orange_days_count=orange_days_count,
        missed_days=missed_days,
        today_cell=today_cell,
        date_range_label=date_range_label,
        milestones=milestones,
        preview_cells=preview_cells,
    )
