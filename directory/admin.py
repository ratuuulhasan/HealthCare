from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from . import models
from .moderation import finish_review


@admin.register(models.Doctor)
class DoctorAdmin(admin.ModelAdmin):
    actions = ["archive_demo_profiles"]
    list_display = ["name", "name_bn", "specialty", "status", "verified", "is_demo"]
    list_filter = ["is_demo", "status", "verified", "active", "specialty"]
    search_fields = ["name", "name_bn", "registration_id"]
    exclude = ["document"]
    readonly_fields = ["verification_file"]

    @admin.action(description="Hide selected demo profiles (keep linked records)")
    def archive_demo_profiles(self, request, queryset):
        count = queryset.filter(is_demo=True).update(active=False)
        self.message_user(request, f"Archived {count} demo profiles. Real profiles were not changed.")

    def save_model(self, request, obj, form, change):
        previous = (
            models.Doctor.objects.select_for_update()
            .filter(pk=obj.pk)
            .values_list("status", flat=True)
            .first()
        )
        super().save_model(request, obj, form, change)
        if previous == "pending" and obj.status in ("approved", "rejected"):
            finish_review(obj)

    def verification_file(self, obj):
        if obj and obj.document:
            return format_html(
                '<a href="{}">Download verification document</a>',
                reverse("document", args=[obj.pk]),
            )
        return "—"


for model in (
    models.Specialty,
    models.Hospital,
    models.Division,
    models.District,
    models.Upazila,
    models.Area,
    models.Chamber,
    models.Schedule,
):
    admin.site.register(model)
