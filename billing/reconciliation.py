from calendar import monthrange

from django.core.exceptions import ValidationError
from django.db import IntegrityError, models, transaction
from django.utils import timezone

from directory.models import Doctor
from .models import Payment, PlanRequest, Subscription


def add_months(value, months):
    year, month = divmod(value.year * 12 + value.month - 1 + months, 12)
    return value.replace(
        year=year, month=month + 1, day=min(value.day, monthrange(year, month + 1)[1])
    )


@transaction.atomic
def reconcile(request_id, actor, data):
    request = (
        PlanRequest.objects.select_for_update()
        .select_related("plan")
        .get(pk=request_id)
    )
    if request.status != "pending":
        raise ValidationError("This request already has a decision.")
    doctor = Doctor.objects.select_for_update().get(pk=request.doctor_id)
    if data["decision"] == "decline":
        request.status = "declined"
    else:
        plan = request.plan
        if (
            plan.chamber_limit is not None
            and doctor.chambers.count() > plan.chamber_limit
        ):
            raise ValidationError(
                "The doctor currently has more chambers than this plan allows."
            )
        paid = plan.code != "basic"
        if paid and (plan.monthly_bdt is None or plan.monthly_bdt <= 0):
            raise ValidationError("Configure the approved BDT price first.")
        if paid and (
            not data.get("verified")
            or not data.get("reference")
            or data.get("amount") != plan.monthly_bdt * request.months
        ):
            raise ValidationError(
                "Verify the merchant receipt, exact BDT amount and unique transaction reference."
            )
        now = timezone.now()
        last = (
            Subscription.objects.filter(doctor=doctor, expires__gt=now)
            .filter(models.Q(plan__code="basic") | models.Q(payment__status="settled"))
            .order_by("-expires")
            .first()
        )
        current = Subscription.active().filter(doctor=doctor).select_related("plan").order_by("-starts").first()
        ranks = {"basic": 0, "standard": 1, "pro": 2}
        upgrade = ranks.get(plan.code, 0) > ranks.get(current.plan.code if current else "basic", 0)
        # Preserve paid remaining time; the upgraded entitlement starts now and
        # adds the purchased duration after the existing paid-through date.
        start = now if upgrade else (last.expires if last else now)
        expiry_base = last.expires if upgrade and last else start
        if upgrade:
            Subscription.objects.filter(doctor=doctor, expires__gt=now).update(expires=models.F("starts"))
            if current:
                Subscription.objects.filter(pk=current.pk).update(expires=now)
        subscription = Subscription.objects.create(
            doctor=doctor,
            plan=plan,
            starts=start,
            expires=add_months(expiry_base, request.months),
        )
        if paid:
            try:
                with transaction.atomic():
                    Payment.objects.create(
                        subscription=subscription,
                        reference=data["reference"],
                        amount=data["amount"],
                        status="settled",
                    )
            except IntegrityError as exc:
                raise ValidationError(
                    "This merchant reference has already been reconciled."
                ) from exc
        request.subscription = subscription
        request.status = "processed"
    request.reviewed_by = actor
    request.reviewed_at = timezone.now()
    request.save(update_fields=["status", "subscription", "reviewed_by", "reviewed_at"])
