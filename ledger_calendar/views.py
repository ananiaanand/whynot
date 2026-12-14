from datetime import date

from django.shortcuts import render

from accounts.services import get_or_create_profile, get_server_today, ledger_login_required

from .services import build_month_calendar, get_selected_day_detail


def _parse_int(raw: str | None) -> int | None:
    if not raw:
        return None
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


@ledger_login_required
def calendar_view(request):
    profile = get_or_create_profile(request.user)
    server_today = get_server_today(profile)
    today = server_today.local_date

    selected_raw = (request.GET.get('date') or '').strip()
    selected_date = today
    if selected_raw:
        try:
            selected_date = date.fromisoformat(selected_raw)
        except ValueError:
            selected_date = today

    req_year = _parse_int(request.GET.get('year'))
    req_month = _parse_int(request.GET.get('month'))
    if req_year and req_month and 1 <= req_month <= 12 and 1900 <= req_year <= 2200:
        year, month = req_year, req_month
    else:
        year, month = selected_date.year, selected_date.month

    view_mode = 'list' if request.GET.get('view') == 'list' else 'grid'

    if request.method == 'POST' and selected_date != today:
        month_data = build_month_calendar(
            request.user,
            profile,
            year=year,
            month=month,
            selected_date=selected_date,
        )
        day_detail = get_selected_day_detail(
            request.user,
            profile,
            selected_date=selected_date,
        )
        return render(
            request,
            'ledger_calendar/calendar.html',
            {
                'server_today': server_today,
                'month_data': month_data,
                'day_detail': day_detail,
                'view_mode': view_mode,
                'write_blocked_error': day_detail.locked_message,
            },
            status=403,
        )

    month_data = build_month_calendar(
        request.user,
        profile,
        year=year,
        month=month,
        selected_date=selected_date,
    )
    day_detail = get_selected_day_detail(
        request.user,
        profile,
        selected_date=selected_date,
    )

    return render(
        request,
        'ledger_calendar/calendar.html',
        {
            'server_today': server_today,
            'month_data': month_data,
            'day_detail': day_detail,
            'view_mode': view_mode,
        },
    )
