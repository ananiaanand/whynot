from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from accounts.services import get_or_create_profile, get_server_today, ledger_login_required
from daily_log.models import SkillEntry
from daily_log.services import get_day_completion_status, get_skill_weekly_summary
from progress.services import build_journey_grid
from reflections.services import get_today_reflection

from .forms import SkillForm
from .services import (
    archive_skill,
    create_skill,
    get_user_skill,
    list_skills_for_user,
    reactivate_skill,
    update_skill,
)


def _build_skill_cards(user, profile, skills_list, today_entries_by_skill):
    return [
        {
            'skill': skill,
            'today_entry': today_entries_by_skill.get(skill.id),
            'weekly': get_skill_weekly_summary(user, profile, skill),
        }
        for skill in skills_list
    ]


@ledger_login_required
def today_view(request):
    profile = get_or_create_profile(request.user)
    server_today = get_server_today(profile)
    groups = list_skills_for_user(request.user)
    active_skills = list(groups.active)
    today_entries = {
        entry.skill_id: entry
        for entry in SkillEntry.objects.filter(
            user=request.user,
            local_date=server_today.local_date,
        )
    }
    today_reflection = get_today_reflection(request.user, profile)
    day_completion = get_day_completion_status(
        request.user,
        profile,
        target_date=server_today.local_date,
    )
    journey_grid = build_journey_grid(request.user, profile)

    return render(
        request,
        'skills/today.html',
        {
            'profile': profile,
            'server_today': server_today,
            'greeting': server_today.greeting_for(profile.display_name),
            'active_skills': active_skills,
            'skill_cards': _build_skill_cards(
                request.user, profile, active_skills, today_entries
            ),
            'archived_count': groups.archived.count(),
            'today_reflection': today_reflection,
            'day_completion': day_completion,
            'journey_grid': journey_grid,
        },
    )


@ledger_login_required
def skill_list_view(request):
    profile = get_or_create_profile(request.user)
    server_today = get_server_today(profile)
    groups = list_skills_for_user(request.user)
    active_skills = list(groups.active)
    archived_skills = list(groups.archived)
    today_entries = {
        entry.skill_id: entry
        for entry in SkillEntry.objects.filter(
            user=request.user,
            local_date=server_today.local_date,
        )
    }
    return render(
        request,
        'skills/skill_list.html',
        {
            'active_skills': active_skills,
            'archived_skills': archived_skills,
            'active_cards': _build_skill_cards(
                request.user, profile, active_skills, today_entries
            ),
            'archived_cards': _build_skill_cards(
                request.user, profile, archived_skills, today_entries
            ),
        },
    )


@ledger_login_required
def skill_create_view(request):
    form = SkillForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        skill = create_skill(
            request.user,
            name=form.cleaned_data['name'],
            description=form.cleaned_data['description'],
            category=form.cleaned_data['category'],
            icon=form.cleaned_data['icon'],
            accent_color=form.cleaned_data['accent_color'],
        )
        messages.success(request, f'Added "{skill.name}" to your ledger.')
        return redirect('skills:detail', skill_id=skill.id)

    return render(
        request,
        'skills/skill_form.html',
        {
            'form': form,
            'is_edit': False,
        },
    )


@ledger_login_required
def skill_detail_view(request, skill_id):
    profile = get_or_create_profile(request.user)
    server_today = get_server_today(profile)
    skill = get_user_skill(request.user, skill_id)
    today_entry = SkillEntry.objects.filter(
        user=request.user,
        skill=skill,
        local_date=server_today.local_date,
    ).first()
    weekly = get_skill_weekly_summary(request.user, profile, skill)
    history_entries = list(
        SkillEntry.objects.filter(
            user=request.user,
            skill=skill,
            local_date__lt=server_today.local_date,
        ).order_by('-local_date')
    )
    return render(
        request,
        'skills/skill_detail.html',
        {
            'skill': skill,
            'server_today': server_today,
            'today_entry': today_entry,
            'weekly': weekly,
            'history_entries': history_entries,
        },
    )


@ledger_login_required
def skill_edit_view(request, skill_id):
    skill = get_user_skill(request.user, skill_id)
    form = SkillForm(request.POST or None, instance=skill)
    if request.method == 'POST' and form.is_valid():
        update_skill(
            skill,
            name=form.cleaned_data['name'],
            description=form.cleaned_data['description'],
            category=form.cleaned_data['category'],
            icon=form.cleaned_data['icon'],
            accent_color=form.cleaned_data['accent_color'],
        )
        messages.success(request, f'Updated "{skill.name}".')
        return redirect('skills:detail', skill_id=skill.id)

    return render(
        request,
        'skills/skill_form.html',
        {
            'form': form,
            'skill': skill,
            'is_edit': True,
        },
    )


@ledger_login_required
def skill_archive_view(request, skill_id):
    skill = get_user_skill(request.user, skill_id)
    if request.method == 'POST':
        archive_skill(skill)
        messages.info(
            request,
            f'Archived "{skill.name}". Historical records remain preserved.',
        )
        return redirect('skills:list')

    return render(
        request,
        'skills/skill_archive_confirm.html',
        {'skill': skill},
    )


@require_POST
@ledger_login_required
def skill_reactivate_view(request, skill_id):
    skill = get_user_skill(request.user, skill_id)
    reactivate_skill(skill)
    messages.success(request, f'Reactivated "{skill.name}".')
    return redirect('skills:list')
