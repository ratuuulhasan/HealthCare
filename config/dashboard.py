from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.db import transaction
from directory.moderation import finish_review
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.forms.models import model_to_dict
from django.http import FileResponse, Http404
from django.views.decorators.http import require_POST
from accounts.models import User
from billing.models import Subscription
from care.models import Appointment, Favorite, Notification, Review
from directory.models import Doctor, Hospital, OwnershipClaim, ProfileChange, Specialty
from care.views import alert


@login_required
def dashboard(request):
    user = request.user
    doctor = Doctor.objects.filter(owner=user).first()
    appointments = (
        Appointment.objects.filter(Q(patient=user) | Q(chamber__doctor__owner=user))
        .select_related("chamber__doctor")
        .order_by("-start")
    )
    context = {
        "doctor": doctor,
        "appointments": appointments,
        "favorites": Favorite.objects.filter(
            patient=user, doctor__status="approved", doctor__active=True
        ).select_related("doctor"),
        "notifications": Notification.objects.filter(user=user).order_by("-created")[
            :30
        ],
        "reviews": Review.objects.filter(Q(patient=user) | Q(doctor__owner=user)),
        "subscriptions": Subscription.active().filter(doctor__owner=user),
    }
    if user.is_staff and user.has_perm("directory.view_doctor"):
        context["stats"] = {
            "Doctors": Doctor.objects.count(),
            "Verified": Doctor.objects.filter(verified=True).count(),
            "Pending": Doctor.objects.filter(status="pending").count(),
            "Hospitals": Hospital.objects.count(),
            "Patients": User.objects.filter(role="patient").count(),
            "Specialties": Specialty.objects.count(),
            "Appointments": Appointment.objects.count(),
            "Reviews": Review.objects.count(),
            "Active subscriptions": Subscription.active().count(),
        }
        context["applications"] = Doctor.objects.filter(status="pending")
        context["changes"] = ProfileChange.objects.select_related("doctor")
        if user.has_perm("directory.change_ownershipclaim"):
            context["claims"] = OwnershipClaim.objects.filter(
                status="pending"
            ).select_related("applicant", "doctor")
    return render(request, "dashboard.html", context)


@require_POST
@permission_required("directory.change_doctor", raise_exception=True)
@transaction.atomic
def moderate(request, pk, action):
    if action in ("approve", "reject"):
        doctor = get_object_or_404(
            Doctor.objects.select_for_update(), pk=pk, status="pending"
        )
        doctor.status = "approved" if action == "approve" else "rejected"
        doctor.save(update_fields=["status"])
        finish_review(doctor)
    elif action in ("accept-change", "decline-change"):
        change = get_object_or_404(ProfileChange.objects.select_for_update(), pk=pk)
        if action == "accept-change":
            from directory.views import EditForm

            doctor = Doctor.objects.select_for_update().get(pk=change.doctor_id)
            values = model_to_dict(doctor, fields=EditForm.Meta.fields)
            form = EditForm({**values, **change.changes}, instance=doctor)
            if form.is_valid():
                form.save()
                if change.photo:
                    from PIL import Image, ImageOps
                    from django.core.files.base import ContentFile
                    from io import BytesIO
                    from uuid import uuid4

                    with change.photo.open("rb") as stream, Image.open(
                        stream
                    ) as source:
                        image = ImageOps.exif_transpose(source).convert("RGB")
                        image.thumbnail((1000, 1000))
                        out = BytesIO()
                        image.save(out, format="JPEG", quality=88)
                    doctor.photo.save(uuid4().hex + ".jpg", ContentFile(out.getvalue()))
            else:
                messages.error(request, "The pending changes require correction.")
                return redirect("dashboard")
        if change.photo:
            storage, name = change.photo.storage, change.photo.name
            transaction.on_commit(lambda: storage.delete(name))
        change.delete()
    return redirect("dashboard")


@permission_required("directory.change_doctor", raise_exception=True)
def photo_review(request, pk):
    change = get_object_or_404(ProfileChange, pk=pk)
    if not change.photo:
        raise Http404
    return FileResponse(
        change.photo.open("rb"),
        as_attachment=True,
        filename="proposed-portrait"
        + change.photo.name[change.photo.name.rfind(".") :],
    )
