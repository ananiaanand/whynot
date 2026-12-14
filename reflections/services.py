from datetime import date

from django.core.exceptions import ValidationError
from django.db import transaction

from accounts.models import Profile
from accounts.services import get_server_today
from daily_log.services import assert_writable_today

from .models import DailyReflection


def get_today_reflection(user, profile: Profile) -> DailyReflection | None:
    today = get_server_today(profile).local_date
    return DailyReflection.objects.filter(user=user, local_date=today).first()


def list_past_reflections(user, profile: Profile) -> list[DailyReflection]:
    today = get_server_today(profile).local_date
    return list(
        DailyReflection.objects.filter(
            user=user,
            local_date__lt=today,
        ).order_by('-local_date')
    )


def upsert_today_reflection(
    user,
    profile: Profile,
    *,
    body: str,
    target_date: date | None = None,
) -> DailyReflection:
    """Create or update today's reflection only; reject past or future dates."""
    today = get_server_today(profile).local_date
    if target_date is not None:
        assert_writable_today(profile, target_date)

    trimmed = (body or '').strip()
    if not trimmed:
        raise ValidationError(
            {'body': 'Write a short field note before saving.'}
        )

    with transaction.atomic():
        reflection, _ = DailyReflection.objects.update_or_create(
            user=user,
            local_date=today,
            defaults={'body': trimmed},
        )
    return reflection
