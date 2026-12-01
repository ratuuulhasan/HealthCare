from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    awaiting_activation = models.BooleanField(default=False)
    email = models.EmailField(unique=True)
    role = models.CharField(
        max_length=12,
        choices=[(x, x.title()) for x in ("patient", "doctor", "moderator", "admin")],
        default="patient",
    )
    phone = models.CharField(max_length=32, blank=True)


class OutboundEmail(models.Model):
    payload = models.JSONField()
    status = models.CharField(max_length=12, default="pending", choices=[
        ("pending", "Pending"), ("sent", "Sent"), ("failed", "Failed")
    ])
    attempts = models.PositiveSmallIntegerField(default=0)
    next_attempt = models.DateTimeField(default=timezone.now, db_index=True)
    created = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    last_error = models.CharField(max_length=100, blank=True)
