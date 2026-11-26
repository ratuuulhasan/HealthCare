from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    awaiting_activation = models.BooleanField(default=False)
    email = models.EmailField(unique=True)
    role = models.CharField(
        max_length=12,
        choices=[(x, x.title()) for x in ("patient", "doctor", "moderator", "admin")],
        default="patient",
    )
    phone = models.CharField(max_length=32, blank=True)
