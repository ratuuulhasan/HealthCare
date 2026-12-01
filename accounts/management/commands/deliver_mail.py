from collections import Counter

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from accounts.mailqueue import deliver_one


class Command(BaseCommand):
    help = "Deliver due queued emails; schedule every minute. No message content is printed."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=100)

    def handle(self, *args, **options):
        if settings.MAIL_DELIVERY_BACKEND == "accounts.mailqueue.DatabaseEmailBackend":
            raise CommandError("MAIL_DELIVERY_BACKEND must not point to the queue itself.")
        if not 1 <= options["limit"] <= 1000:
            raise CommandError("Limit must be between 1 and 1000.")
        results = Counter()
        for _ in range(options["limit"]):
            status = deliver_one()
            if status is None:
                break
            results[status] += 1
        self.stdout.write(f"Sent: {results['sent']}; deferred: {results['pending']}; failed: {results['failed']}")
