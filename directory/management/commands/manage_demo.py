import json
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models.deletion import ProtectedError
from directory.models import Doctor, Chamber, Schedule


class Command(BaseCommand):
    help = "Prepare screenshot demo profiles, or preview/remove only marked demo profiles."

    def add_arguments(self, parser):
        parser.add_argument("action", choices=["prepare", "remove"])
        parser.add_argument("--apply", action="store_true")

    @transaction.atomic
    def handle(self, action, apply, **options):
        if action == "prepare":
            if not settings.DEBUG:
                raise CommandError("Demo preparation is restricted to development.")
            inventory = json.loads((settings.BASE_DIR / "static/images/reference.json").read_text(encoding="utf-8-sig"))
            count = 0
            for row in inventory["portraits"]:
                doctor = Doctor.objects.filter(slug=Path(row["path"]).stem,
                    reference_photo="images/" + row["path"], owner__isnull=True).first()
                if not doctor:
                    continue
                doctor.is_demo = True
                doctor.consultation_types = doctor.consultation_types or ["In-Clinic Visit"]
                if doctor.min_fee is None:
                    doctor.min_fee = 500
                doctor.save(update_fields=["is_demo", "consultation_types", "min_fee"])
                if not doctor.chambers.exists():
                    chamber = Chamber.objects.create(doctor=doctor, name="ডেমো চেম্বার", address="নমুনা ঠিকানা — বাস্তব চেম্বার নয়", fee=doctor.min_fee)
                    for day in range(6):
                        Schedule.objects.create(chamber=chamber, weekday=day, opens="16:00", closes="20:00")
                doctor.chambers.filter(name="ডেমো চেম্বার", address="নমুনা ঠিকানা — বাস্তব চেম্বার নয়").update(fee=doctor.min_fee)
                count += 1
            self.stdout.write(f"Demo profiles prepared: {count}. Apply: {apply}")
        else:
            doctors = list(Doctor.objects.filter(is_demo=True))
            self.stdout.write(f"Marked demo profiles: {len(doctors)}. Apply: {apply}")
            if apply:
                removed = archived = 0
                for doctor in doctors:
                    try:
                        with transaction.atomic():
                            doctor.delete()
                        removed += 1
                    except ProtectedError:
                        doctor.active = False
                        doctor.save(update_fields=["active"])
                        archived += 1
                self.stdout.write(f"Deleted: {removed}; archived due to linked bookings/billing: {archived}")
        if not apply:
            transaction.set_rollback(True)
