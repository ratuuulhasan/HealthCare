from datetime import timedelta
from unittest.mock import patch

from django.core import mail
from django.core.management import call_command
from django.db import transaction
from django.test import TestCase, override_settings
from django.utils import timezone

from accounts.mailqueue import deliver_one
from accounts.models import OutboundEmail, User
from accounts.views import send_activation


@override_settings(EMAIL_BACKEND="accounts.mailqueue.DatabaseEmailBackend",
                   MAIL_DELIVERY_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class MailQueueTests(TestCase):
    def enqueue(self):
        mail.send_mail("Test", "Private token", None, ["recipient@example.invalid"])
        return OutboundEmail.objects.get()

    def test_success_purges_payload_and_does_not_send_twice(self):
        item = self.enqueue()
        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(deliver_one(), "sent")
        self.assertIsNone(deliver_one())
        self.assertEqual(len(mail.outbox), 1)
        item.refresh_from_db()
        self.assertEqual(item.payload, {})
        self.assertIsNotNone(item.sent_at)

    def test_retry_is_delayed_bounded_and_error_is_redacted(self):
        item = self.enqueue()
        with patch("accounts.mailqueue.get_connection", side_effect=OSError("secret-password")):
            for attempt in range(1, 6):
                self.assertEqual(deliver_one(), "failed" if attempt == 5 else "pending")
                item.refresh_from_db()
                self.assertEqual(item.attempts, attempt)
                self.assertEqual(item.last_error, "OSError")
                self.assertIsNone(deliver_one())
                OutboundEmail.objects.filter(pk=item.pk).update(next_attempt=timezone.now())
        item.refresh_from_db()
        self.assertEqual(item.payload, {})

    def test_expired_email_is_not_sent(self):
        item = self.enqueue()
        OutboundEmail.objects.filter(pk=item.pk).update(created=timezone.now() - timedelta(hours=25))
        self.assertEqual(deliver_one(), "failed")
        item.refresh_from_db()
        self.assertEqual(item.last_error, "Expired")
        self.assertEqual(len(mail.outbox), 0)

    def test_transaction_rollback_does_not_leave_email(self):
        with self.assertRaises(ValueError), transaction.atomic():
            self.enqueue()
            raise ValueError("rollback")
        self.assertFalse(OutboundEmail.objects.exists())

    def test_html_headers_and_attachments_round_trip(self):
        message = mail.EmailMultiAlternatives("Test", "Text", "sender@example.invalid",
            ["to@example.invalid"], bcc=["bcc@example.invalid"], reply_to=["reply@example.invalid"])
        message.attach_alternative("<p>HTML</p>", "text/html")
        message.attach("test.bin", b"\x00\xff", "application/octet-stream")
        message.send()
        deliver_one()
        sent = mail.outbox[0]
        self.assertEqual(sent.alternatives[0].content, "<p>HTML</p>")
        self.assertEqual(sent.attachments[0].content, b"\x00\xff")
        self.assertEqual(sent.bcc, ["bcc@example.invalid"])
        self.assertIn("Message-ID", sent.extra_headers)

    def test_activation_and_password_reset_use_queue(self):
        user = User.objects.create_user("emailtest", "emailtest@example.invalid", "Test-long-password-292")
        send_activation(user)
        self.client.post("/accounts/password_reset/", {"email": user.email})
        self.assertEqual(OutboundEmail.objects.count(), 2)
        self.assertEqual(len(mail.outbox), 0)
        call_command("deliver_mail", limit=10, verbosity=0)
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(OutboundEmail.objects.filter(status="sent").count(), 2)
