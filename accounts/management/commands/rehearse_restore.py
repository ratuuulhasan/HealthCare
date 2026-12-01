from django.core.management.base import BaseCommand
from config.backup import rehearse


class Command(BaseCommand):
    help = "Verify a local backup in a temporary database, compare counts, then remove that database."

    def add_arguments(self, parser):
        parser.add_argument("bundle")

    def handle(self, *args, **options):
        tables = rehearse(options["bundle"])
        self.stdout.write(f"Restore verified: {tables} tables match; upload archives verified. Temporary database removed.")
