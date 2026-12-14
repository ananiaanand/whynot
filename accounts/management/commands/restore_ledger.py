from pathlib import Path

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = 'Restore Practice Ledger data from a JSON backup created by backup_ledger.'

    def add_arguments(self, parser):
        parser.add_argument(
            'input_path',
            help='Path to the backup JSON file.',
        )
        parser.add_argument(
            '--flush',
            action='store_true',
            help='Clear existing database rows before restoring.',
        )

    def handle(self, *args, **options):
        input_path = Path(options['input_path'])
        if not input_path.exists():
            raise CommandError(f'Backup file not found: {input_path}')

        with transaction.atomic():
            if options['flush']:
                call_command('flush', interactive=False, verbosity=0)
            call_command('loaddata', str(input_path), verbosity=0)

        self.stdout.write(
            self.style.SUCCESS(f'Restored backup from {input_path}')
        )
