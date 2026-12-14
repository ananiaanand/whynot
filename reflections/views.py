from datetime import date

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from accounts.services import get_or_create_profile, get_server_today, ledger_login_required
from daily_log.services import DateLockedError

from .forms import DailyReflectionForm
from .models import DailyReflection
from .services import (
    get_today_reflection,
    list_past_reflections,
    upsert_today_reflection,
)


@ledger_login_required
def reflections_home_view(request):
    profile = get_or_create_profile(request.user)
    server_today = get_server_today(profile)
    today_reflection = get_today_reflection(request.user, profile)

    form = DailyReflectionForm(
        request.POST or None,
        instance=today_reflection,
    )
    save_state = 'saved' if today_reflection is not None else 'idle'

    if request.method == 'POST':
        if form.is_valid():
            try:
                today_reflection = upsert_today_reflection(
                    request.user,
                    profile,
                    body=form.cleaned_data['body'],
                )
                messages.success(
                    request,
                    'Recorded. One more day, one more mark.',
                )
                save_state = 'saved'
                form = DailyReflectionForm(instance=today_reflection)
            except (DateLockedError, ValidationError) as exc:
                save_state = 'error'
                form.add_error(None, str(exc))
        else:
            save_state = 'error'

    past_reflections = list_past_reflections(request.user, profile)

    return render(
        request,
        'reflections/reflection_home.html',
        {
            'server_today': server_today,
            'today_reflection': today_reflection,
            'form': form,
            'save_state': save_state,
            'past_reflections': past_reflections,
        },
    )


@require_POST
@ledger_login_required
def reflection_autosave_view(request):
    """AJAX endpoint for saving today's field note without losing drafts."""
    profile = get_or_create_profile(request.user)
    body = request.POST.get('body', '')
    target_date_str = request.POST.get('local_date', '').strip()
    target_date = None
    if target_date_str:
        try:
            target_date = date.fromisoformat(target_date_str)
        except ValueError:
            return JsonResponse({'error': 'Invalid date format.'}, status=400)

    try:
        reflection = upsert_today_reflection(
            request.user,
            profile,
            body=body,
            target_date=target_date,
        )
    except DateLockedError as exc:
        return JsonResponse({'error': str(exc)}, status=403)
    except ValidationError as exc:
        return JsonResponse({'error': exc.messages[0]}, status=400)

    return JsonResponse(
        {
            'status': 'saved',
            'local_date': reflection.local_date.isoformat(),
            'updated_at': reflection.updated_at.isoformat(),
        }
    )


@ledger_login_required
def reflection_by_date_view(request, target_date: str):
    profile = get_or_create_profile(request.user)
    server_today = get_server_today(profile)
    today = server_today.local_date

    try:
        parsed_date = date.fromisoformat(target_date)
    except ValueError:
        return render(
            request,
            'reflections/reflection_date.html',
            {'invalid_date': True, 'target_date_raw': target_date},
            status=404,
        )

    if request.method == 'POST' and parsed_date != today:
        locked_msg = (
            'This page is part of your history. You can revisit it, but not rewrite it.'
            if parsed_date < today
            else 'Not yet. This day is still ahead.'
        )
        return render(
            request,
            'reflections/reflection_date.html',
            {
                'target_date': parsed_date,
                'date_relation': 'past' if parsed_date < today else 'future',
                'locked_message': locked_msg,
                'reflection': DailyReflection.objects.filter(
                    user=request.user, local_date=parsed_date
                ).first(),
            },
            status=403,
        )

    if parsed_date == today:
        return reflections_home_view(request)

    reflection = DailyReflection.objects.filter(
        user=request.user,
        local_date=parsed_date,
    ).first()
    relation = 'past' if parsed_date < today else 'future'
    locked_message = (
        'This page is part of your history. You can revisit it, but not rewrite it.'
        if relation == 'past'
        else 'Not yet. This day is still ahead.'
    )

    return render(
        request,
        'reflections/reflection_date.html',
        {
            'target_date': parsed_date,
            'date_relation': relation,
            'locked_message': locked_message,
            'reflection': reflection,
        },
    )
