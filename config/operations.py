from django.apps import apps
from django.contrib.admin.models import ADDITION, CHANGE, LogEntry
from django.contrib.auth.decorators import user_passes_test
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.forms import modelform_factory
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

# Explicit field lists keep passwords, private files and gateway settlement out of generic forms.
RESOURCES = {
    "accounts": ("accounts.User", ["first_name", "last_name", "phone", "is_active"]),
    "doctors": (
        "directory.Doctor",
        ["active", "verified", "featured", "seo_title", "seo_description"],
    ),
    "appointments": ("care.Appointment", []),
    "navigation": (
        "publishing.NavigationLink",
        ["label", "path", "position", "placement", "active"],
    ),
    "hospitals": (
        "directory.Hospital",
        [
            "name",
            "name_bn",
            "slug",
            "kind",
            "location",
            "address",
            "description",
            "facilities",
            "departments",
            "email",
            "phone",
            "website",
            "map_url",
            "logo",
            "cover",
            "verified",
        ],
    ),
    "specialties": (
        "directory.Specialty",
        ["name", "name_bn", "slug", "description", "image"],
    ),
    "divisions": ("directory.Division", ["name", "name_bn", "slug"]),
    "districts": ("directory.District", ["name", "name_bn", "slug", "division"]),
    "upazilas": ("directory.Upazila", ["name", "name_bn", "slug", "district"]),
    "areas": ("directory.Area", ["name", "name_bn", "slug", "upazila"]),
    "chambers": (
        "directory.Chamber",
        ["doctor", "name", "hospital", "address", "fee", "phone"],
    ),
    "schedules": ("directory.Schedule", ["chamber", "weekday", "opens", "closes"]),
    "reviews": ("care.Review", ["approved", "reported"]),
    "content": (
        "publishing.Article",
        [
            "kind",
            "name",
            "name_bn",
            "slug",
            "body",
            "description",
            "category",
            "specialty",
            "author",
            "tags",
            "image",
            "published",
        ],
    ),
    "categories": ("publishing.Category", ["name", "name_bn", "slug"]),
    "contacts": ("publishing.Contact", []),
    "subscribers": ("publishing.Subscriber", ["active"]),
    "plans": ("billing.Plan", ["code", "label", "monthly_bdt", "chamber_limit"]),
    "billing-requests": ("billing.PlanRequest", []),
    "payments": ("billing.Payment", []),
    "subscriptions": ("billing.Subscription", []),
    "settings": ("publishing.Setting", ["key", "value"]),
    "activity": ("admin.LogEntry", []),
}


def allowed(user, model, action):
    return user.has_perm(f"{model._meta.app_label}.{action}_{model._meta.model_name}")


@user_passes_test(lambda u: u.is_active and u.is_staff)
def operations(request, resource=None, pk=None, new=False):
    if resource is None:
        keys = [
            key
            for key, (label, _) in RESOURCES.items()
            if allowed(request.user, apps.get_model(label), "view")
        ]
        return render(request, "operations.html", {"keys": keys})
    if resource not in RESOURCES:
        raise Http404
    label, fields = RESOURCES[resource]
    model = apps.get_model(label)
    if not allowed(request.user, model, "view"):
        raise PermissionDenied
    can_add = (
        bool(fields)
        and resource
        not in ("accounts", "doctors", "reviews", "subscribers", "billing-requests")
        and allowed(request.user, model, "add")
    )
    if pk is None and not new:
        page = Paginator(model.objects.order_by("-pk"), 30).get_page(
            request.GET.get("page")
        )
        return render(
            request,
            "operations.html",
            {"page": page, "resource": resource, "can_add": can_add},
        )
    if new and not can_add:
        raise PermissionDenied
    obj = None if new else get_object_or_404(model, pk=pk)
    can_edit = fields and (can_add if new else allowed(request.user, model, "change"))
    if resource == "accounts" and (
        obj.is_staff or obj.is_superuser or obj.awaiting_activation
    ):
        can_edit = False
    if not can_edit:
        if request.method == "POST":
            raise PermissionDenied
        names = {
            "accounts": ["username", "email", "role", "is_active"],
            "doctors": ["name", "name_bn", "status", "verified", "active", "specialty"],
        }.get(resource, [f.name for f in model._meta.fields])
        values = [
            (model._meta.get_field(name).verbose_name, getattr(obj, name))
            for name in names
        ]
        return render(
            request,
            "operations.html",
            {"resource": resource, "values": values, "record": obj},
        )
    form = modelform_factory(model, fields=fields)(
        request.POST or None, request.FILES or None, instance=obj
    )
    if form.is_valid():
        obj = form.save()
        LogEntry.objects.create(
            user=request.user,
            content_type=ContentType.objects.get_for_model(model),
            object_id=str(obj.pk),
            object_repr=str(obj)[:200],
            action_flag=ADDITION if new else CHANGE,
            change_message=", ".join(form.changed_data),
        )
        return redirect("ops-list", resource)
    return render(
        request,
        "form.html",
        {"form": form, "heading": resource.replace("-", " ").title()},
    )
