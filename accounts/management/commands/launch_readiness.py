from urllib.parse import urlsplit

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from accounts.models import OutboundEmail
from billing.bkash import configured
from directory.models import Doctor


class Command(BaseCommand):
    help = "Read-only configuration checks. Does not send email or contact a payment gateway."

    def handle(self, *args, **options):
        origin = urlsplit(settings.PUBLIC_ORIGIN)
        checks = {
            "No active demo profiles": not Doctor.objects.filter(is_demo=True, active=True).exists(),
            "Production mode": not settings.DEBUG,
            "Public HTTPS origin": origin.scheme == "https" and bool(origin.hostname),
            "Restricted allowed hosts": bool(settings.ALLOWED_HOSTS) and "*" not in settings.ALLOWED_HOSTS,
            "Secure cookies and redirect": settings.SESSION_COOKIE_SECURE and settings.CSRF_COOKIE_SECURE and settings.SECURE_SSL_REDIRECT,
            "Durable mail queue": settings.EMAIL_BACKEND == "accounts.mailqueue.DatabaseEmailBackend",
            "SMTP delivery backend": settings.MAIL_DELIVERY_BACKEND == "django.core.mail.backends.smtp.EmailBackend",
            "SMTP configuration": bool(settings.EMAIL_HOST and settings.EMAIL_HOST != "localhost" and settings.EMAIL_HOST_USER and settings.EMAIL_HOST_PASSWORD),
            "Sender address": "@" in settings.DEFAULT_FROM_EMAIL and not settings.DEFAULT_FROM_EMAIL.endswith("@localhost"),
            "Shared cache": "locmem" not in settings.CACHES["default"]["BACKEND"].lower(),
            "bKash credentials and activation": bool(configured()),
            "bKash production mode": settings.BKASH_LIVE,
            "bKash callback matches public origin": settings.BKASH_CALLBACK_ORIGIN.rstrip("/") == settings.PUBLIC_ORIGIN and origin.scheme == "https",
        }
        for label, passed in checks.items():
            self.stdout.write(f"{'PASS' if passed else 'TODO'}: {label}")
        due = OutboundEmail.objects.filter(status="pending", next_attempt__lte=timezone.now()).count()
        failed = OutboundEmail.objects.filter(status="failed").count()
        self.stdout.write(f"Email queue: {due} due, {failed} failed. Verify worker schedule separately.")
        self.stdout.write("Configuration checks do not verify SMTP arrival, merchant acceptance, backups or deployed HTTPS.")
        if not all(checks.values()):
            raise CommandError("Launch configuration is incomplete. No settings were changed.")
