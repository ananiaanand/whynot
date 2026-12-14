from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from .forms import EmailSignInForm, EmailSignUpForm, ProfileTimezoneForm
from .services import COMMON_IANA_TIMEZONES, get_or_create_profile


def signin_view(request):
    if request.user.is_authenticated:
        return redirect('skills:today')

    form = EmailSignInForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        profile = get_or_create_profile(request.user)
        if not profile.timezone_confirmed:
            return redirect('accounts:timezone_onboarding')
        return redirect('skills:today')

    return render(
        request,
        'accounts/auth.html',
        {
            'form': form,
            'mode': 'signin',
        },
    )


def signup_view(request):
    if request.user.is_authenticated:
        return redirect('skills:today')

    form = EmailSignUpForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect('accounts:timezone_onboarding')

    return render(
        request,
        'accounts/auth.html',
        {
            'form': form,
            'mode': 'signup',
        },
    )


@require_POST
@login_required
def signout_view(request):
    logout(request)
    return redirect('accounts:signin')


@login_required
def timezone_onboarding_view(request):
    profile = get_or_create_profile(request.user)
    if profile.timezone_confirmed:
        return redirect('skills:today')

    form = ProfileTimezoneForm(request.POST or None, instance=profile)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Timezone confirmed. Welcome to your ledger.')
        return redirect('skills:today')

    return render(
        request,
        'accounts/profile_timezone.html',
        {
            'form': form,
            'is_onboarding': True,
            'common_timezones': COMMON_IANA_TIMEZONES,
        },
    )


@login_required
def profile_preferences_view(request):
    profile = get_or_create_profile(request.user)
    form = ProfileTimezoneForm(request.POST or None, instance=profile)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Preferences saved.')
        return redirect('skills:today')

    return render(
        request,
        'accounts/profile_timezone.html',
        {
            'form': form,
            'is_onboarding': False,
            'common_timezones': COMMON_IANA_TIMEZONES,
        },
    )
