from django.core.exceptions import ValidationError
from .booking import create_booking
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from directory.models import Doctor
from .forms import BookingForm, ReviewForm
from .models import Appointment, Favorite, Review, Notification


def alert(user, message):
    Notification.objects.create(user=user, message=message)
    if user.email:
        send_mail(
            "Best Doctor",
            message,
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
            fail_silently=True,
        )


def appointment_directory(request):
    doctors = (
        Doctor.public()
        .filter(chambers__schedules__isnull=False)
        .exclude(consultation_types=[])
        .distinct()
    )
    return render(request, "appointment-directory.html", {"doctors": doctors})


@login_required
def book(request, slug):
    doctor = get_object_or_404(Doctor.public(), slug=slug)
    form = BookingForm(request.POST or None, doctor=doctor)
    if form.is_valid():
        try:
            booking = create_booking(patient=request.user, data=form.cleaned_data)
        except (IntegrityError, ValidationError) as error:
            form.add_error("start", error if isinstance(error, ValidationError) else "Another patient requested this slot.")
        else:
            alert(
                request.user,
                "Your appointment request is pending chamber confirmation.",
            )
            if doctor.owner:
                alert(
                    doctor.owner,
                    "A new appointment request is waiting in your dashboard.",
                )
            return redirect("dashboard")
    return render(
        request,
        "form.html",
        {"form": form, "heading": f"Request an appointment · {doctor}"},
    )


@login_required
def review(request, slug):
    doctor = get_object_or_404(Doctor.public(), slug=slug)
    form = ReviewForm(request.POST or None)
    if form.is_valid():
        obj, created = Review.objects.get_or_create(
            patient=request.user, doctor=doctor, defaults=form.cleaned_data
        )
        messages.info(
            request,
            (
                "Review submitted for moderation."
                if created
                else "You have already reviewed this doctor."
            ),
        )
        return redirect(doctor)
    return render(request, "form.html", {"form": form, "heading": f"Review {doctor}"})


@login_required
@require_POST
def favorite(request, slug):
    doctor = get_object_or_404(Doctor.public(), slug=slug)
    obj, created = Favorite.objects.get_or_create(patient=request.user, doctor=doctor)
    if not created:
        obj.delete()
    return redirect(doctor)


@login_required
@require_POST
def report(request, pk):
    review = get_object_or_404(Review, pk=pk, approved=True)
    review.reported = True
    review.save(update_fields=["reported"])
    return redirect(review.doctor)


@login_required
@require_POST
def transition(request, pk, state):
    with transaction.atomic():
        booking = get_object_or_404(
            Appointment.objects.select_for_update().select_related("chamber__doctor"),
            pk=pk,
        )
        owner = (
            request.user.pk == booking.chamber.doctor.owner_id
            or request.user.has_perm("care.change_appointment")
        )
        may_cancel = owner or request.user.pk == booking.patient_id
        allowed = (
            state == "cancelled"
            and may_cancel
            and booking.status in ("pending", "confirmed")
        ) or (
            owner
            and (booking.status, state)
            in (("pending", "confirmed"), ("confirmed", "completed"))
        )
        if allowed:
            booking.status = state
            booking.save(update_fields=["status"])
            transaction.on_commit(
                lambda: alert(
                    booking.patient, f"Appointment status changed to {state}."
                )
            )
    return redirect("dashboard")
