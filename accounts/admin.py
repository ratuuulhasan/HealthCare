from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, OutboundEmail


@admin.register(User)
class AccountAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Directory", {"fields": ("role", "phone")}),)


@admin.register(OutboundEmail)
class OutboundEmailAdmin(admin.ModelAdmin):
    list_display = ["id", "status", "attempts", "created", "next_attempt", "sent_at", "last_error"]
    list_filter = ["status"]
    fields = readonly_fields = list_display

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
