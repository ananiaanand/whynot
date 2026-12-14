from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render

from accounts.services import get_or_create_profile, get_server_today, ledger_login_required
from skills.services import get_user_skill

from .forms import SkillEntryForm
from .models import SkillEntry
from .services import (
    ArchivedSkillError,
    DateLockedError,
    DuplicateEntryError,
    create_today_skill_entry,
    update_today_skill_entry,
)


@ledger_login_required
def log_today_skill_view(request, skill_id):
    profile = get_or_create_profile(request.user)
    skill = get_user_skill(request.user, skill_id)
    server_today = get_server_today(profile)
    existing_today = SkillEntry.objects.filter(
        user=request.user,
        skill=skill,
        local_date=server_today.local_date,
    ).first()

    if skill.is_archived:
        messages.warning(
            request,
            'This skill is archived. Reactivate it before logging today.',
        )
        return redirect('skills:detail', skill_id=skill.id)

    form = SkillEntryForm(request.POST or None)
    conflict_error = None

    if request.method == 'POST':
        if existing_today is not None:
            conflict_error = 'Already logged today for this skill.'
        elif form.is_valid():
            try:
                create_today_skill_entry(
                    request.user,
                    profile,
                    skill,
                    minutes=form.cleaned_data['minutes'],
                    rating=form.cleaned_data['rating'],
                    note=form.cleaned_data['note'],
                )
                messages.success(
                    request,
                    'Recorded. One more day, one more mark.',
                )
                return redirect('skills:detail', skill_id=skill.id)
            except DuplicateEntryError as exc:
                conflict_error = str(exc)
            except (ArchivedSkillError, DateLockedError, ValidationError) as exc:
                conflict_error = str(exc)

    return render(
        request,
        'daily_log/log_today.html',
        {
            'skill': skill,
            'server_today': server_today,
            'form': form,
            'existing_today': existing_today,
            'conflict_error': conflict_error,
            'is_edit': False,
        },
        status=409 if conflict_error else 200,
    )


@ledger_login_required
def edit_today_skill_view(request, skill_id):
    profile = get_or_create_profile(request.user)
    skill = get_user_skill(request.user, skill_id)
    server_today = get_server_today(profile)
    entry = SkillEntry.objects.filter(
        user=request.user,
        skill=skill,
        local_date=server_today.local_date,
    ).first()

    if entry is None:
        return redirect('daily_log:log_today', skill_id=skill.id)

    form = SkillEntryForm(request.POST or None, instance=entry)
    error_message = None

    if request.method == 'POST' and form.is_valid():
        try:
            update_today_skill_entry(
                request.user,
                profile,
                entry,
                minutes=form.cleaned_data['minutes'],
                rating=form.cleaned_data['rating'],
                note=form.cleaned_data['note'],
            )
            messages.success(request, 'Updated today’s practice entry.')
            return redirect('skills:detail', skill_id=skill.id)
        except (DateLockedError, ValidationError) as exc:
            error_message = str(exc)

    return render(
        request,
        'daily_log/log_today.html',
        {
            'skill': skill,
            'server_today': server_today,
            'form': form,
            'existing_today': entry,
            'conflict_error': error_message,
            'is_edit': True,
        },
    )
