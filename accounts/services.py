from dataclasses import dataclass
from datetime import date, datetime
from functools import wraps
from zoneinfo import ZoneInfo

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.utils import timezone

from .models import Profile

COMMON_IANA_TIMEZONES: tuple[str, ...] = (
    'Asia/Kolkata',
    'UTC',
    'Europe/London',
    'Europe/Berlin',
    'America/New_York',
    'America/Chicago',
    'America/Denver',
    'America/Los_Angeles',
    'Asia/Dubai',
    'Asia/Singapore',
    'Asia/Tokyo',
    'Australia/Sydney',
)


@dataclass(frozen=True)
class ServerToday:
    """Server-authoritative local date & time in the user's IANA timezone."""

    local_date: date
    local_datetime: datetime
    timezone_name: str
    server_utc: datetime

    @property
    def header_label(self) -> str:
        return self.local_date.strftime('%A · %d %b %Y').upper()

    @property
    def greeting_prefix(self) -> str:
        hour = self.local_datetime.hour
        if hour < 12:
            return 'Good morning'
        if hour < 18:
            return 'Good afternoon'
        return 'Good evening'

    def greeting_for(self, display_name: str) -> str:
        name = (display_name or '').strip()
        if name:
            return f'{self.greeting_prefix}, {name}.'
        return f'{self.greeting_prefix}.'


def get_or_create_profile(user) -> Profile:
    profile, _ = Profile.objects.get_or_create(user=user)
    return profile


def get_server_today(profile: Profile) -> ServerToday:
    """Calculate 'today' on the server from UTC + user's configured IANA timezone."""
    server_utc = timezone.now()
    tz = ZoneInfo(profile.timezone)
    local_dt = server_utc.astimezone(tz)
    return ServerToday(
        local_date=local_dt.date(),
        local_datetime=local_dt,
        timezone_name=profile.timezone,
        server_utc=server_utc,
    )


def ledger_login_required(view_func):
    """Require an authenticated user AND confirmed timezone onboarding."""

    @login_required
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        profile = get_or_create_profile(request.user)
        if not profile.timezone_confirmed:
            return redirect('accounts:timezone_onboarding')
        return view_func(request, *args, **kwargs)

    return _wrapped
