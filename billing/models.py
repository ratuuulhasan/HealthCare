from django.db import models
from django.conf import settings
from django.utils import timezone
import uuid
from directory.models import Doctor


class Plan(models.Model):
    code = models.SlugField(unique=True)
    label = models.CharField(max_length=100)
    chamber_limit = models.PositiveSmallIntegerField(null=True, blank=True)
    monthly_bdt = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )

    def __str__(self):
        return self.label


class Subscription(models.Model):
    doctor = models.ForeignKey(Doctor, on_delete=models.PROTECT)
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT)
    starts = models.DateTimeField()
    expires = models.DateTimeField()

    @classmethod
    def active(cls):
        now = timezone.now()
        settled = Payment.objects.filter(
            subscription_id=models.OuterRef("pk"), status="settled"
        )
        return cls.objects.filter(starts__lte=now, expires__gt=now).filter(
            models.Q(plan__code="basic") | models.Q(models.Exists(settled))
        )


class Payment(models.Model):
    subscription = models.ForeignKey(Subscription, on_delete=models.PROTECT)
    reference = models.CharField(max_length=120, unique=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(
        max_length=20,
        choices=[(x, x) for x in ("pending", "settled", "failed")],
        default="pending",
    )


class PlanRequest(models.Model):
    subscription = models.OneToOneField(
        Subscription, on_delete=models.PROTECT, null=True, blank=True
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    doctor = models.ForeignKey(Doctor, on_delete=models.PROTECT)
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT)
    months = models.PositiveSmallIntegerField()
    created = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=16,
        choices=[(x, x.title()) for x in ("pending", "processed", "declined")],
        default="pending",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["doctor"],
                condition=models.Q(status="pending"),
                name="one_pending_plan_request",
            )
        ]


class BkashCheckout(models.Model):
    request = models.OneToOneField(PlanRequest, on_delete=models.PROTECT)
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_id = models.CharField(max_length=120, unique=True, null=True, blank=True)
    checkout_url = models.URLField(max_length=2000, blank=True)
    status = models.CharField(max_length=20, default="created")
    created = models.DateTimeField(auto_now_add=True)
