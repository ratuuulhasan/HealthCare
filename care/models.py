from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from directory.models import Chamber, Doctor


class Appointment(models.Model):
    patient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    chamber = models.ForeignKey(Chamber, on_delete=models.PROTECT)
    start = models.DateTimeField()
    consultation = models.CharField(max_length=30)
    visit = models.CharField(
        max_length=25,
        choices=[(x, x) for x in ("New patient", "Follow up", "Report show")],
    )
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=32)
    message = models.TextField(blank=True)
    fee = models.PositiveIntegerField(null=True)
    status = models.CharField(
        max_length=15,
        choices=[
            (x, x.title()) for x in ("pending", "confirmed", "cancelled", "completed")
        ],
        default="pending",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["chamber", "start"],
                condition=~models.Q(status="cancelled"),
                name="one_active_chamber_slot",
            )
        ]


class Review(models.Model):
    patient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    doctor = models.ForeignKey(Doctor, related_name="reviews", on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    body = models.TextField(max_length=3000)
    approved = models.BooleanField(default=False)
    reported = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["patient", "doctor"], name="one_patient_review"
            )
        ]


class Favorite(models.Model):
    patient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE)

    class Meta:
        unique_together = ["patient", "doctor"]


class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    message = models.TextField()
    created = models.DateTimeField(auto_now_add=True)
