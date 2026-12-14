from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from accounts.services import get_or_create_profile, get_server_today, ledger_login_required
from daily_log.services import get_day_completion_status
from skills.models import Skill

from .forms import CompanionMessageForm, CompanionPreferenceForm
from .services import (
    RateLimitExceededError,
    flag_companion_message,
    get_or_create_companion_preferences,
    get_or_create_today_conversation,
    post_user_message_and_reply,
    snooze_companion,
    toggle_companion_enabled,
    toggle_mute_companion,
)
from .voice import get_stt_provider

MAX_VOICE_AUDIO_BYTES = 5 * 1024 * 1024


@ledger_login_required
def companion_home_view(request):
    profile = get_or_create_profile(request.user)
    server_today = get_server_today(profile)
    prefs = get_or_create_companion_preferences(request.user)
    conv = get_or_create_today_conversation(request.user, profile)
    day_completion = get_day_completion_status(
        request.user, profile, target_date=server_today.local_date
    )
    active_skills = list(
        Skill.objects.filter(user=request.user, is_archived=False).order_by(
            'created_at', 'name'
        )
    )

    msg_form = CompanionMessageForm(request.POST or None)
    pref_form = CompanionPreferenceForm(instance=prefs)
    rate_error = None
    http_status = 200

    if request.method == 'POST' and 'send_message' in request.POST:
        if not prefs.companion_enabled:
            messages.info(
                request,
                'Companion is currently disabled. Enable it below to chat.',
            )
            return redirect('companion:home')
        if msg_form.is_valid():
            try:
                post_user_message_and_reply(
                    request.user,
                    profile,
                    content=msg_form.cleaned_data['content'],
                )
                return redirect('companion:home')
            except RateLimitExceededError as exc:
                rate_error = str(exc)
                http_status = 429

    latest_companion_msg = conv.messages.filter(role='companion').last()
    history_messages = list(conv.messages.all())

    return render(
        request,
        'companion/companion.html',
        {
            'server_today': server_today,
            'prefs': prefs,
            'conversation': conv,
            'latest_companion_msg': latest_companion_msg,
            'history_messages': history_messages,
            'day_completion': day_completion,
            'lead_skill': active_skills[0] if active_skills else None,
            'msg_form': msg_form,
            'pref_form': pref_form,
            'rate_error': rate_error,
        },
        status=http_status,
    )


@require_POST
@ledger_login_required
def companion_chat_api_view(request):
    profile = get_or_create_profile(request.user)
    prefs = get_or_create_companion_preferences(request.user)
    if not prefs.companion_enabled:
        return JsonResponse({'error': 'Companion is currently disabled.'}, status=403)

    content = (request.POST.get('content') or '').strip()
    if not content:
        return JsonResponse({'error': 'Write a short message first.'}, status=400)

    try:
        user_msg, bot_msg = post_user_message_and_reply(
            request.user,
            profile,
            content=content,
        )
    except RateLimitExceededError as exc:
        return JsonResponse({'error': str(exc)}, status=429)

    return JsonResponse(
        {
            'user_message': user_msg.content,
            'companion_message': bot_msg.content,
            'suggested_action': bot_msg.suggested_action,
            'character_state': bot_msg.conversation.character_state,
        }
    )


@require_POST
@ledger_login_required
def companion_transcribe_view(request):
    prefs = get_or_create_companion_preferences(request.user)
    if not prefs.voice_enabled:
        return JsonResponse(
            {'error': 'Enable voice controls in Companion Privacy first.'},
            status=403,
        )

    audio_file = request.FILES.get('audio')
    if audio_file is None:
        return JsonResponse({'error': 'No audio clip provided.'}, status=400)
    if audio_file.size > MAX_VOICE_AUDIO_BYTES:
        return JsonResponse({'error': 'Audio clip exceeds 5 MB limit.'}, status=400)

    provider = get_stt_provider()
    try:
        result = provider.transcribe(audio_file.read())
    except RuntimeError as exc:
        return JsonResponse({'error': str(exc)}, status=501)

    return JsonResponse({'text': result.text, 'provider': result.provider})


@require_POST
@ledger_login_required
def companion_control_view(request):
    profile = get_or_create_profile(request.user)
    action = request.POST.get('action', '').strip()

    if action == 'snooze':
        snooze_companion(request.user, profile, minutes=30)
        messages.info(request, 'Companion snoozed for 30 minutes.')
        return redirect('skills:today')
    if action == 'mute':
        toggle_mute_companion(request.user, muted=True)
        messages.info(request, 'Companion prompts muted.')
        return redirect('companion:home')
    if action == 'unmute':
        toggle_mute_companion(request.user, muted=False)
        messages.success(request, 'Companion prompts unmuted.')
        return redirect('companion:home')
    if action == 'disable':
        toggle_companion_enabled(request.user, enabled=False)
        messages.info(request, 'Companion disabled.')
        return redirect('skills:today')
    if action == 'enable':
        toggle_companion_enabled(request.user, enabled=True)
        messages.success(request, 'Companion enabled.')
        return redirect('companion:home')
    if action == 'save_prefs':
        prefs = get_or_create_companion_preferences(request.user)
        form = CompanionPreferenceForm(request.POST, instance=prefs)
        if form.is_valid():
            form.save()
            messages.success(request, 'Companion preferences saved.')
        return redirect('companion:home')

    return redirect('companion:home')


@require_POST
@ledger_login_required
def companion_report_view(request, message_id):
    flag_companion_message(request.user, message_id)
    messages.info(
        request,
        'Response flagged for review. Keeping things kind and helpful.',
    )
    return redirect('companion:home')
