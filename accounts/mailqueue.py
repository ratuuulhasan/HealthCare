"""Durable transactional mail. Delivery is at-least-once, not exactly-once."""
import base64
from datetime import timedelta
from email.utils import make_msgid, formatdate

from django.conf import settings
from django.core.mail import EmailMultiAlternatives, get_connection
from django.core.mail.backends.base import BaseEmailBackend
from django.db import transaction
from django.utils import timezone

from .models import OutboundEmail


class DatabaseEmailBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        count = 0
        for message in email_messages or []:
            if not message.recipients():
                continue
            # Validate headers before persisting; callers cannot inject headers.
            message.message()
            attachments = []
            for attachment in message.attachments:
                if not isinstance(attachment, tuple) or len(attachment) != 3:
                    raise ValueError("Queue supports standard Django attachments only.")
                name, content, mimetype = attachment
                binary = isinstance(content, bytes)
                attachments.append([name, base64.b64encode(content).decode() if binary else content, mimetype, binary])
            headers = dict(message.extra_headers)
            headers.setdefault("Message-ID", make_msgid())
            headers.setdefault("Date", formatdate(localtime=False))
            OutboundEmail.objects.create(payload={
                "subject": message.subject, "body": message.body, "from_email": message.from_email,
                "to": message.to, "cc": message.cc, "bcc": message.bcc, "reply_to": message.reply_to,
                "headers": headers, "alternatives": list(getattr(message, "alternatives", [])),
                "attachments": attachments, "encoding": message.encoding,
                "content_subtype": message.content_subtype,
            })
            count += 1
        return count


def restore_message(payload, connection):
    data = dict(payload)
    attachments = data.pop("attachments")
    subtype = data.pop("content_subtype")
    encoding = data.pop("encoding")
    message = EmailMultiAlternatives(connection=connection, **data)
    message.encoding = encoding
    message.content_subtype = subtype
    for name, content, mimetype, binary in attachments:
        message.attach(name, base64.b64decode(content) if binary else content, mimetype)
    return message


@transaction.atomic
def deliver_one():
    """Lock one due item so concurrent workers don't send it simultaneously."""
    now = timezone.now()
    item = (OutboundEmail.objects.select_for_update(skip_locked=True)
            .filter(status="pending", next_attempt__lte=now).order_by("next_attempt", "pk").first())
    if item is None:
        return None
    if item.created < now - timedelta(hours=24):
        item.status, item.last_error, item.payload = "failed", "Expired", {}
    else:
        item.attempts += 1
        try:
            with get_connection(settings.MAIL_DELIVERY_BACKEND, fail_silently=False) as connection:
                if restore_message(item.payload, connection).send() != 1:
                    raise RuntimeError("Backend did not accept message")
        except Exception as error:
            # Never store SMTP text: it can contain credentials, addresses or tokens.
            item.last_error = type(error).__name__[:100]
            if item.attempts >= 5:
                item.status, item.payload = "failed", {}
            else:
                item.next_attempt = now + timedelta(minutes=2 ** item.attempts)
        else:
            item.status, item.sent_at, item.last_error = "sent", timezone.now(), ""
            item.payload = {}  # Purge activation/reset tokens after successful delivery.
    item.save(update_fields=["status", "attempts", "next_attempt", "sent_at", "last_error", "payload"])
    return item.status
