from django.contrib import admin
from .models import Subscription, Payment, Plan, PlanRequest, BkashCheckout

admin.site.register([Subscription, Payment, Plan, PlanRequest])


@admin.register(BkashCheckout)
class BkashCheckoutAdmin(admin.ModelAdmin):
    list_display = ["request", "payment_id", "amount", "status", "created"]
    search_fields = ["payment_id", "request__doctor__name"]
    readonly_fields = [field.name for field in BkashCheckout._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
