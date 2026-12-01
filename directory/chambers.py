from django import forms
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.forms import inlineformset_factory
from django.shortcuts import get_object_or_404, render, redirect
from billing.models import Subscription
from care.booking import covers_slot
from care.models import Appointment
from django.utils import timezone
from .models import Chamber, Closure, Doctor, Schedule
from .forms import DAYS


class ChamberForm(forms.ModelForm):
    class Meta:
        model = Chamber
        fields = ["name", "hospital", "address", "phone", "fee"]


class ScheduleForm(forms.ModelForm):
    weekday = forms.TypedChoiceField(choices=enumerate(DAYS), coerce=int)

    class Meta:
        model = Schedule
        fields = ["weekday", "opens", "closes"]
        widgets = {
            key: forms.TimeInput(attrs={"type": "time"}, format="%H:%M")
            for key in ("opens", "closes")
        }


@login_required
@transaction.atomic
def chambers(request, pk=None):
    doctor = get_object_or_404(
        Doctor.objects.select_for_update(), owner=request.user, status="approved"
    )
    chamber = (
        get_object_or_404(Chamber, doctor=doctor, pk=pk)
        if pk
        else Chamber(doctor=doctor)
    )
    form = ChamberForm(request.POST or None, instance=chamber)
    schedules = inlineformset_factory(
        Chamber, Schedule, form=ScheduleForm, extra=1, can_delete=True
    )(request.POST or None, instance=chamber)
    closures = inlineformset_factory(
        Chamber,
        Closure,
        fields=["date"],
        extra=1,
        can_delete=True,
        widgets={"date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")},
    )(request.POST or None, instance=chamber)
    if form.is_valid() and schedules.is_valid() and closures.is_valid():
        sub = (
            Subscription.active()
            .filter(doctor=doctor)
            .select_related("plan")
            .order_by("-starts")
            .first()
        )
        limit = sub.plan.chamber_limit if sub else 1
        if not pk and limit is not None and doctor.chambers.count() >= limit:
            form.add_error(None, "Your plan's chamber limit has been reached.")
        else:
            with transaction.atomic():
                form.save()
                schedules.save()
                closures.save()
                updated = Chamber.objects.prefetch_related("schedules", "closures").get(pk=form.instance.pk)
                conflict = any(not covers_slot(updated, start) for start in
                    Appointment.objects.filter(chamber=updated, start__gte=timezone.now(),
                        status__in=["pending", "confirmed"]).values_list("start", flat=True))
                if conflict:
                    transaction.set_rollback(True)
                    form.add_error(None, "This schedule would close an existing appointment. Reschedule or cancel the appointment first.")
                else:
                    return redirect("chambers")
    return render(
        request,
        "directory/chambers.html",
        {"form": form, "schedules": schedules, "closures": closures, "doctor": doctor},
    )
