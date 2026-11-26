from datetime import date, datetime, time, timedelta

from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone

from directory.models import Chamber
from .models import Appointment


def slots(request, pk):
    chamber = get_object_or_404(
        Chamber.objects.prefetch_related("schedules", "closures"),
        pk=pk,
        doctor__status="approved",
        doctor__active=True,
    )
    try:
        day = date.fromisoformat(request.GET.get("date", ""))
    except ValueError:
        return JsonResponse({"error": "Choose a date."}, status=400)
    if day < timezone.localdate() or day >= date.max:
        return JsonResponse({"slots": []})
    start = timezone.make_aware(datetime.combine(day, time.min))
    end = start + timedelta(days=1)
    reserved = set(
        Appointment.objects.filter(chamber=chamber, start__gte=start, start__lt=end)
        .exclude(status="cancelled")
        .values_list("start", flat=True)
    )
    result = []
    now = timezone.now()
    while start < end:
        if start > now and start not in reserved and chamber.available(start):
            result.append(start.strftime("%H:%M"))
        start += timedelta(minutes=30)
    return JsonResponse({"slots": result})
