from django.core.management.base import BaseCommand
from config.backup import create_bundle


class Command(BaseCommand):
    help = "Back up PostgreSQL and local uploads into .backups (private; never commit)."

    def handle(self, *args, **options):
        bundle = create_bundle()
        self.stdout.write(f"Backup complete: {bundle.name}")
        self.stdout.write("Keep this private. Pause uploads/writes for a coordinated filesystem/database backup.")
