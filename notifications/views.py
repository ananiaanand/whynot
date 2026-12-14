import json

from django.contrib import messages
from django.contrib.auth import logout
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from accounts.services import get_or_create_profile, get_server_today, ledger_login_required
from daily_log.services import get_day_completion_status

from .forms import DeleteAccountForm, NotificationPreferenceForm
from .models import NotificationEvent
from .services import (
    acknowledge_notification_event,
    build_user_export_payload,
    build_user_export_zip_bytes,
    dismiss_notification_event,
    evaluate_due_reminders_for_user,
    get_or_create_notification_preferences,
    list_active_reminders_today,
)


@ledger_login_required
def reminder_centre_view(request):
    profile = get_or_create_profile(request.user)
    server_today = get_server_today(profile)
    prefs = get_or_create_notification_preferences(request.user)

    evaluate_due_reminders_for_user(request.user, profile)
    active_today = list_active_reminders_today(request.user, profile)
    recent_events = list(
        NotificationEvent.objects.filter(user=request.user).order_by(
            '-local_date', '-created_at'
        )[:25]
    )
    day_completion = get_day_completion_status(
        request.user, profile, target_date=server_today.local_date
    )

    return render(
        request,
        'notifications/reminder_centre.html',
        {
            'server_today': server_today,
            'prefs': prefs,
            'active_today': active_today,
            'recent_events': recent_events,
            'day_completion': day_completion,
        },
    )


@require_POST
@ledger_login_required
def acknowledge_event_view(request, event_id):
    acknowledge_notification_event(request.user, event_id)
    messages.success(request, 'Reminder acknowledged.')
    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER')
    if next_url and next_url.startswith('/'):
        return redirect(next_url)
    return redirect('notifications:centre')


@require_POST
@ledger_login_required
def dismiss_event_view(request, event_id):
    dismiss_notification_event(request.user, event_id)
    messages.info(request, 'Reminder dismissed.')
    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER')
    if next_url and next_url.startswith('/'):
        return redirect(next_url)
    return redirect('notifications:centre')


@ledger_login_required
def poll_due_reminders_view(request):
    profile = get_or_create_profile(request.user)
    newly_delivered = evaluate_due_reminders_for_user(request.user, profile)
    return JsonResponse(
        {
            'reminders': [
                {
                    'id': str(ev.id),
                    'kind': ev.kind,
                    'kind_label': ev.get_kind_display(),
                    'message_body': ev.message_body,
                }
                for ev in newly_delivered
            ]
        }
    )


@ledger_login_required
def settings_home_view(request):
    profile = get_or_create_profile(request.user)
    server_today = get_server_today(profile)
    prefs = get_or_create_notification_preferences(request.user)

    form = NotificationPreferenceForm(request.POST or None, instance=prefs)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Notification settings saved.')
        return redirect('notifications:settings')

    return render(
        request,
        'notifications/settings.html',
        {
            'profile': profile,
            'server_today': server_today,
            'prefs': prefs,
            'form': form,
        },
    )


@ledger_login_required
def export_json_view(request):
    profile = get_or_create_profile(request.user)
    server_today = get_server_today(profile)
    payload = build_user_export_payload(request.user, profile)
    filename = f'practice-ledger-export-{server_today.local_date.isoformat()}.json'
    response = HttpResponse(
        json.dumps(payload, indent=2),
        content_type='application/json; charset=utf-8',
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


@ledger_login_required
def export_csv_zip_view(request):
    profile = get_or_create_profile(request.user)
    server_today = get_server_today(profile)
    zip_bytes = build_user_export_zip_bytes(request.user, profile)
    filename = f'practice-ledger-csv-{server_today.local_date.isoformat()}.zip'
    response = HttpResponse(zip_bytes, content_type='application/zip')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


@ledger_login_required
def delete_account_view(request):
    form = DeleteAccountForm(request.user, request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = request.user
        logout(request)
        user.delete()
        messages.info(request, 'Your ledger account and records have been deleted.')
        return redirect('accounts:signin')

    return render(
        request,
        'notifications/delete_account.html',
        {'form': form},
    )
