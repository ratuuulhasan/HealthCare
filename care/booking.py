"""Shared booking rules for HTML and API requests."""
from datetime import datetime, time, timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from directory.models import Chamber, Doctor
from .models import Appointment


def covers_slot(chamber, start):
    # Check every schedule/closure boundary, including midnight and seconds.
    end = start + timedelta(minutes=30)
    points = {start, end - timedelta(microseconds=1)}
    local = timezone.localtime(start)
    schedules = list(chamber.schedules.all())
    closed_dates = {closure.date for closure in chamber.closures.all()}
    for offset in (-1, 0, 1):
        day = local.date() + timedelta(days=offset)
        points.add(timezone.make_aware(datetime.combine(day, time.min)))
        for schedule in schedules:
            for clock in (schedule.opens, schedule.closes):
                points.add(timezone.make_aware(datetime.combine(day, clock)))
    def is_open(point):
        local_point = timezone.localtime(point)
        if local_point.date() in closed_dates:
            return False
        weekday, clock = local_point.weekday(), local_point.time()
        return any(
            (weekday == slot.weekday and slot.opens <= clock < slot.closes)
            if slot.opens < slot.closes else
            ((weekday == slot.weekday and clock >= slot.opens) or
             ((weekday - 1) % 7 == slot.weekday and clock < slot.closes))
            for slot in schedules
        )
    return all(is_open(point) for point in points if start <= point < end)


def validate_slot(chamber, start):
    if (start <= timezone.now() or start.minute not in (0, 30)
            or start.second or start.microsecond):
        raise ValidationError("Select a future half-hour slot.")
    if not covers_slot(chamber, start):
        raise ValidationError("The chamber must be open for the entire 30-minute visit.")
    if Appointment.objects.filter(
        chamber__doctor_id=chamber.doctor_id,
        start__gt=start - timedelta(minutes=30),
        start__lt=start + timedelta(minutes=30),
    ).exclude(status="cancelled").exists():
        raise ValidationError("This doctor is already booked at that time.")


@transaction.atomic
def create_booking(*, patient, data):
    doctor = Doctor.objects.select_for_update().get(pk=data["chamber"].doctor_id)
    if doctor.status != "approved" or not doctor.active:
        raise ValidationError("This doctor is unavailable.")
    chamber = Chamber.objects.prefetch_related("schedules", "closures").get(
        pk=data["chamber"].pk, doctor=doctor
    )
    if data["consultation"] not in doctor.consultation_types:
        raise ValidationError("This consultation type is no longer available.")
    validate_slot(chamber, data["start"])
    fields = {key: data[key] for key in (
        "start", "consultation", "visit", "name", "phone", "message"
    ) if key in data}
    return Appointment.objects.create(patient=patient, chamber=chamber, fee=chamber.fee, **fields)
