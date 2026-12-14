from django.contrib import messages
from django.shortcuts import redirect

from accounts.services import get_or_create_profile, ledger_login_required

from .forms import BaselineStartDateForm
from .services import (
    get_or_create_journey_baseline,
    update_journey_start_date,
)


@ledger_login_required
def journey_view(request):
    """Redirect legacy /journey/ GETs to Today, where the 1,509-day block lives."""
    profile = get_or_create_profile(request.user)
    baseline = get_or_create_journey_baseline(request.user, profile)

    if request.method == 'POST':
        form = BaselineStartDateForm(request.POST)
        if form.is_valid():
            update_journey_start_date(
                baseline,
                profile,
                form.cleaned_data['start_date'],
            )
            messages.success(request, 'Journey baseline schedule updated.')

    return redirect('skills:today')
