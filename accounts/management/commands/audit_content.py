import json
from django.core.management.base import BaseCommand
from django.db.models import Count, Q
from django.db.models.functions import Lower, Trim
from directory.models import Doctor, Hospital, Division, District, Upazila
from publishing.models import Article


class Command(BaseCommand):
    help = "Read-only aggregate source-data audit; does not print names or contact details."

    def handle(self, *args, **options):
        public = Doctor.public()
        duplicate_names = Doctor.objects.annotate(normalized=Lower(Trim("name"))).values("normalized").annotate(total=Count("pk")).filter(total__gt=1).count()
        result = {
            "public_doctors": public.count(), "pending_doctors": Doctor.objects.filter(status="pending").count(),
            "public_unverified": public.filter(verified=False).count(),
            "public_missing_location": public.filter(location=None).count(),
            "public_without_chambers": public.filter(chambers__isnull=True).count(),
            "public_without_consultation_types": public.filter(consultation_types=[]).count(),
            "possible_duplicate_doctor_name_groups": duplicate_names,
            "hospitals": Hospital.objects.count(),
            "hospitals_missing_contact": Hospital.objects.filter(phone="", email="").count(),
            "hospitals_missing_location": Hospital.objects.filter(location=None).count(),
            "divisions": Division.objects.count(), "districts": District.objects.count(), "upazilas": Upazila.objects.count(),
            "published_blog": Article.objects.filter(kind="blog", published=True).count(),
            "draft_articles": Article.objects.filter(published=False).count(),
        }
        self.stdout.write(json.dumps(result, indent=2))
