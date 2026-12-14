from companion.services import is_companion_eligible_for_prompt
from notifications.models import NotificationKind
from notifications.services import (
    evaluate_due_reminders_for_user,
    list_active_reminders_today,
)

from .services import get_or_create_profile, get_server_today


def ledger_context(request):
    """Expose profile, server today, active reminders, and companion prompt state."""
    if not getattr(request, 'user', None) or not request.user.is_authenticated:
        return {
            'user_profile': None,
            'server_today': None,
            'active_reminders': [],
            'companion_prompt_active': False,
        }

    profile = get_or_create_profile(request.user)
    active_reminders = []
    companion_prompt_active = False

    if profile.timezone_confirmed:
        evaluate_due_reminders_for_user(request.user, profile)
        active_reminders = list_active_reminders_today(request.user, profile)
        has_2230 = any(
            ev.kind == NotificationKind.COMPANION_2230 for ev in active_reminders
        )
        if has_2230:
            companion_prompt_active = is_companion_eligible_for_prompt(
                request.user, profile
            )

    return {
        'user_profile': profile,
        'server_today': get_server_today(profile),
        'active_reminders': active_reminders,
        'companion_prompt_active': companion_prompt_active,
    }
