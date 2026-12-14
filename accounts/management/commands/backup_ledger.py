from pathlib import Path

from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Create a portable JSON backup fixture of all Practice Ledger data.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--output',
            default='practice_ledger_backup.json',
            help='Output JSON file path.',
        )

    def handle(self, *args, **options):
        output_path = Path(options['output'])
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with output_path.open('w', encoding='utf-8') as handle:
            call_command(
                'dumpdata',
                'auth.User',
                'accounts',
                'skills',
                'daily_log',
                'reflections',
                'progress',
                'notifications',
                'companion',
                indent=2,
                use_natural_primary_keys=False,
                stdout=handle,
            )

        self.stdout.write(
            self.style.SUCCESS(f'Backup written to {output_path}')
        )
