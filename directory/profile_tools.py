from io import BytesIO

import qrcode
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_safe
from .models import Doctor


@require_safe
def profile_qr(request, slug):
    doctor = get_object_or_404(Doctor.public(), slug=slug)
    image = qrcode.make(request.build_absolute_uri(doctor.get_absolute_url()))
    output = BytesIO()
    image.save(output, format="PNG")
    response = HttpResponse(output.getvalue(), content_type="image/png")
    if request.GET.get("download") == "1":
        response["Content-Disposition"] = 'attachment; filename="doctor-profile-qr.png"'
    return response
