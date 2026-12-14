import csv
import io
import zipfile
from datetime import time

from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from accounts.models import Profile
from accounts.services import get_server_today
from companion.models import CompanionConversation, CompanionPreference
from daily_log.models import SkillEntry
from daily_log.services import get_day_completion_status
from progress.models import JourneyBaseline
from reflections.models import DailyReflection
from skills.models import Skill

from .models import (
    NotificationEvent,
    NotificationKind,
    NotificationPreference,
    NotificationStatus,
)

_MORNING_MESSAGES = (
    'Good morning. Pick one thing worth getting better at today.',
    'A fresh page is open. Even ten steady minutes count.',
    'Start small today — consistency beats heroic bursts.',
)

_EVENING_MESSAGES = (
    "You don't need a perfect day. Give your effort a place in the record.",
    'Evening check-in: what felt worth practising today?',
    'A quiet line in your field note or one short session closes the day cleanly.',
)

_CHECKIN_MESSAGES = (
    "Quick check-in: have you recorded today's practice or reflection?",
    'Still time for a small mark today — a quick practice log or a two-line note.',
)

_COMPANION_MESSAGES = (
    "Hey, pause a second. What got in the way today? Let's choose one small next step.",
    'Before the day ends, want to name one small step or jot a quick field note?',
)


def get_or_create_notification_preferences(user) -> NotificationPreference:
    prefs, _ = NotificationPreference.objects.get_or_create(user=user)
    return prefs


def is_in_quiet_hours(local_time: time, prefs: NotificationPreference) -> bool:
    if not prefs.quiet_hours_enabled:
        return False
    start = prefs.quiet_start
    end = prefs.quiet_end
    if start == end:
        return False
    if start < end:
        return start <= local_time < end
    # Overnight quiet window (e.g. 23:00 to 07:00)
    return local_time >= start or local_time < end


def pick_reminder_message(
    kind: str,
    local_date,
    *,
    display_name: str = '',
    primary_skill_name: str = '',
) -> str:
    idx = local_date.toordinal()
    if kind == NotificationKind.MORNING:
        base = _MORNING_MESSAGES[idx % len(_MORNING_MESSAGES)]
        if primary_skill_name:
            return f'{base} ({primary_skill_name} is waiting when you are ready.)'
        return base
    if kind == NotificationKind.EVENING:
        return _EVENING_MESSAGES[idx % len(_EVENING_MESSAGES)]
    if kind == NotificationKind.CHECKIN_2200:
        return _CHECKIN_MESSAGES[idx % len(_CHECKIN_MESSAGES)]
    prefix = f'{display_name.strip()}, ' if display_name.strip() else ''
    msg = _COMPANION_MESSAGES[idx % len(_COMPANION_MESSAGES)]
    return f'{prefix}{msg[0].lower()}{msg[1:]}' if prefix else msg


def evaluate_due_reminders_for_user(
    user,
    profile: Profile,
) -> list[NotificationEvent]:
    """Evaluate and deduplicate today's reminder events in user's local timezone."""
    prefs = get_or_create_notification_preferences(user)
    if not prefs.notifications_enabled:
        return []

    server_today = get_server_today(profile)
    today = server_today.local_date
    local_time = server_today.local_datetime.time().replace(tzinfo=None)

    if is_in_quiet_hours(local_time, prefs):
        return []

    completion = get_day_completion_status(user, profile, target_date=today)
    first_skill = (
        Skill.objects.filter(user=user, is_archived=False)
        .order_by('created_at')
        .values_list('name', flat=True)
        .first()
        or ''
    )

    schedule = [
        (NotificationKind.MORNING, prefs.morning_enabled, prefs.morning_time, False),
        (NotificationKind.EVENING, prefs.evening_enabled, prefs.evening_time, False),
        (
            NotificationKind.CHECKIN_2200,
            prefs.checkin_enabled,
            prefs.checkin_time,
            True,
        ),
        (
            NotificationKind.COMPANION_2230,
            prefs.companion_enabled,
            prefs.companion_time,
            True,
        ),
    ]

    existing_kinds = set(
        NotificationEvent.objects.filter(
            user=user,
            local_date=today,
        ).values_list('kind', flat=True)
    )

    created_or_due: list[NotificationEvent] = []
    for kind, enabled, scheduled_time, requires_incomplete in schedule:
        if not enabled or local_time < scheduled_time:
            continue
        if kind in existing_kinds:
            continue

        if requires_incomplete and completion.is_complete:
            status = NotificationStatus.SUPPRESSED
        else:
            status = NotificationStatus.DELIVERED

        message = pick_reminder_message(
            kind,
            today,
            display_name=profile.display_name,
            primary_skill_name=first_skill,
        )
        try:
            with transaction.atomic():
                event = NotificationEvent.objects.create(
                    user=user,
                    local_date=today,
                    kind=kind,
                    status=status,
                    message_body=message,
                )
            if status == NotificationStatus.DELIVERED:
                created_or_due.append(event)
        except IntegrityError:
            # Already deduplicated by database constraint.
            continue

    return created_or_due


def list_active_reminders_today(user, profile: Profile) -> list[NotificationEvent]:
    today = get_server_today(profile).local_date
    return list(
        NotificationEvent.objects.filter(
            user=user,
            local_date=today,
            status=NotificationStatus.DELIVERED,
        ).order_by('created_at')
    )


def acknowledge_notification_event(user, event_id) -> NotificationEvent:
    event = get_object_or_404(NotificationEvent, id=event_id, user=user)
    if event.status != NotificationStatus.ACKNOWLEDGED:
        event.status = NotificationStatus.ACKNOWLEDGED
        event.acknowledged_at = timezone.now()
        event.save(update_fields=['status', 'acknowledged_at', 'updated_at'])
    return event


def dismiss_notification_event(user, event_id) -> NotificationEvent:
    event = get_object_or_404(NotificationEvent, id=event_id, user=user)
    if event.status != NotificationStatus.DISMISSED:
        event.status = NotificationStatus.DISMISSED
        event.acknowledged_at = timezone.now()
        event.save(update_fields=['status', 'acknowledged_at', 'updated_at'])
    return event


def build_user_export_payload(user, profile: Profile) -> dict:
    """Build portable JSON payload containing all user-owned ledger data (PRD FR-10)."""
    prefs = get_or_create_notification_preferences(user)
    baseline = JourneyBaseline.objects.filter(user=user).first()
    comp_pref = CompanionPreference.objects.filter(user=user).first()

    return {
        'exported_at_utc': timezone.now().isoformat(),
        'schema_version': '1.0',
        'profile': {
            'id': str(profile.id),
            'email': user.email,
            'display_name': profile.display_name,
            'timezone': profile.timezone,
            'completion_rule': profile.completion_rule,
            'week_start_day': profile.week_start_day,
            'reduced_motion_override': profile.reduced_motion_override,
            'created_at': profile.created_at.isoformat(),
        },
        'skills': [
            {
                'id': str(s.id),
                'name': s.name,
                'category': s.category,
                'description': s.description,
                'icon': s.icon,
                'accent_color': s.accent_color,
                'is_archived': s.is_archived,
                'archived_at': s.archived_at.isoformat() if s.archived_at else None,
                'created_at': s.created_at.isoformat(),
            }
            for s in Skill.objects.filter(user=user).order_by('created_at')
        ],
        'skill_entries': [
            {
                'id': str(e.id),
                'skill_id': str(e.skill_id),
                'skill_name': e.skill.name,
                'local_date': e.local_date.isoformat(),
                'minutes': e.minutes,
                'rating': e.rating,
                'note': e.note,
                'created_at': e.created_at.isoformat(),
                'updated_at': e.updated_at.isoformat(),
            }
            for e in SkillEntry.objects.filter(user=user)
            .select_related('skill')
            .order_by('-local_date')
        ],
        'daily_reflections': [
            {
                'id': str(r.id),
                'local_date': r.local_date.isoformat(),
                'body': r.body,
                'created_at': r.created_at.isoformat(),
                'updated_at': r.updated_at.isoformat(),
            }
            for r in DailyReflection.objects.filter(user=user).order_by('-local_date')
        ],
        'journey_baseline': (
            {
                'id': str(baseline.id),
                'start_date': (
                    baseline.start_date.isoformat() if baseline.start_date else None
                ),
                'active_anchor_date': baseline.active_anchor_date.isoformat(),
                'completed_days': baseline.completed_days,
                'total_days': baseline.total_days,
                'source': baseline.source,
                'status': baseline.status,
                'imported_at': baseline.imported_at.isoformat(),
            }
            if baseline
            else None
        ),
        'notification_preferences': {
            'notifications_enabled': prefs.notifications_enabled,
            'morning_enabled': prefs.morning_enabled,
            'morning_time': prefs.morning_time.strftime('%H:%M'),
            'evening_enabled': prefs.evening_enabled,
            'evening_time': prefs.evening_time.strftime('%H:%M'),
            'checkin_enabled': prefs.checkin_enabled,
            'checkin_time': prefs.checkin_time.strftime('%H:%M'),
            'companion_enabled': prefs.companion_enabled,
            'companion_time': prefs.companion_time.strftime('%H:%M'),
            'quiet_hours_enabled': prefs.quiet_hours_enabled,
            'quiet_start': prefs.quiet_start.strftime('%H:%M'),
            'quiet_end': prefs.quiet_end.strftime('%H:%M'),
        },
        'notification_events': [
            {
                'id': str(ev.id),
                'local_date': ev.local_date.isoformat(),
                'kind': ev.kind,
                'status': ev.status,
                'message_body': ev.message_body,
                'acknowledged_at': (
                    ev.acknowledged_at.isoformat() if ev.acknowledged_at else None
                ),
                'created_at': ev.created_at.isoformat(),
            }
            for ev in NotificationEvent.objects.filter(user=user).order_by(
                '-local_date', '-created_at'
            )
        ],
        'companion_preferences': (
            {
                'companion_enabled': comp_pref.companion_enabled,
                'is_muted': comp_pref.is_muted,
                'share_journal_context': comp_pref.share_journal_context,
                'voice_enabled': comp_pref.voice_enabled,
            }
            if comp_pref
            else None
        ),
        'companion_conversations': [
            {
                'id': str(c.id),
                'local_date': c.local_date.isoformat(),
                'character_state': c.character_state,
                'messages': [
                    {
                        'role': m.role,
                        'content': m.content,
                        'suggested_action': m.suggested_action,
                        'created_at': m.created_at.isoformat(),
                    }
                    for m in c.messages.all()
                ],
            }
            for c in CompanionConversation.objects.filter(user=user)
            .prefetch_related('messages')
            .order_by('-local_date')
        ],
    }


def _csv_bytes(headers: list[str], rows: list[list]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    writer.writerows(rows)
    return buf.getvalue().encode('utf-8')


def build_user_export_zip_bytes(user, profile: Profile) -> bytes:
    """Create a ZIP bundle containing CSV files for skills, logs, reflections, and baseline."""
    payload = build_user_export_payload(user, profile)
    zip_buffer = io.BytesIO()

    with zipfile.ZipFile(zip_buffer, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            'skills.csv',
            _csv_bytes(
                ['id', 'name', 'category', 'description', 'is_archived', 'created_at'],
                [
                    [
                        s['id'],
                        s['name'],
                        s['category'],
                        s['description'],
                        s['is_archived'],
                        s['created_at'],
                    ]
                    for s in payload['skills']
                ],
            ),
        )
        zf.writestr(
            'skill_entries.csv',
            _csv_bytes(
                ['id', 'skill_id', 'skill_name', 'local_date', 'minutes', 'rating', 'note'],
                [
                    [
                        e['id'],
                        e['skill_id'],
                        e['skill_name'],
                        e['local_date'],
                        e['minutes'],
                        e['rating'],
                        e['note'],
                    ]
                    for e in payload['skill_entries']
                ],
            ),
        )
        zf.writestr(
            'daily_reflections.csv',
            _csv_bytes(
                ['id', 'local_date', 'body', 'updated_at'],
                [
                    [r['id'], r['local_date'], r['body'], r['updated_at']]
                    for r in payload['daily_reflections']
                ],
            ),
        )
        b = payload['journey_baseline']
        zf.writestr(
            'journey_baseline.csv',
            _csv_bytes(
                ['start_date', 'active_anchor_date', 'completed_days', 'total_days', 'status', 'source'],
                (
                    [[
                        b['start_date'] or '',
                        b['active_anchor_date'],
                        b['completed_days'],
                        b['total_days'],
                        b['status'],
                        b['source'],
                    ]]
                    if b
                    else []
                ),
            ),
        )

    return zip_buffer.getvalue()
