from django.core.management.base import BaseCommand

from accounts.models import Profile
from notifications.services import evaluate_due_reminders_for_user


class Command(BaseCommand):
    help = 'Evaluate and record due daily reminders in each user IANA timezone.'

    def handle(self, *args, **options):
        delivered_count = 0
        for profile in Profile.objects.select_related('user').filter(
            timezone_confirmed=True
        ):
            events = evaluate_due_reminders_for_user(profile.user, profile)
            delivered_count += len(events)
        self.stdout.write(
            self.style.SUCCESS(
                f'Evaluated reminders. Newly delivered events: {delivered_count}'
            )
        )
