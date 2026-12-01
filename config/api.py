from django.db import IntegrityError, transaction
from rest_framework import mixins, permissions, serializers, viewsets
from rest_framework.routers import DefaultRouter

from accounts.models import User
from billing.models import Subscription
from django.core.exceptions import ValidationError
from care.booking import create_booking
from care.forms import BookingForm
from care.models import Appointment, Review
from care.views import alert
from directory.models import (
    Doctor,
    Chamber,
    Hospital,
    Specialty,
    Division,
    District,
    Upazila,
)
from directory.search import search
from publishing.models import Article, Contact


def public_resource(
    model, fields, queryset=None, search_fields=("name", "name_bn"), resource_name=None
):
    meta = type("Meta", (), {"model": model, "fields": fields})
    serializer = type(
        (resource_name or model.__name__) + "Serializer",
        (serializers.ModelSerializer,),
        {"Meta": meta},
    )
    return type(
        model.__name__ + "ViewSet",
        (viewsets.ReadOnlyModelViewSet,),
        {
            "serializer_class": serializer,
            "queryset": queryset if queryset is not None else model.objects.all(),
            "permission_classes": [permissions.AllowAny],
            "search_fields": search_fields,
            "ordering_fields": fields,
        },
    )


DoctorResource = public_resource(
    Doctor,
    [
        "id",
        "slug",
        "name",
        "name_bn",
        "specialty",
        "additional_specialties",
        "hospital",
        "degrees",
        "designation",
        "photo",
        "experience",
        "location",
        "about",
        "services",
        "phone",
        "whatsapp",
        "website",
        "consultation_types",
        "min_fee",
        "max_fee",
        "verified",
        "is_demo",
        "featured",
    ],
    Doctor.public(),
)


class DoctorViewSet(DoctorResource):
    def get_queryset(self):
        return search(self.request.query_params)


class AppointmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Appointment
        fields = [
            "id",
            "chamber",
            "start",
            "consultation",
            "visit",
            "name",
            "phone",
            "message",
            "status",
            "fee",
        ]
        read_only_fields = ["status", "fee"]

    def validate(self, attrs):
        doctor = attrs["chamber"].doctor
        if doctor.status != "approved" or not doctor.active:
            raise serializers.ValidationError("This doctor is unavailable.")
        data = dict(attrs, chamber=attrs["chamber"].pk)
        form = BookingForm(data, doctor=doctor)
        if not form.is_valid():
            raise serializers.ValidationError(form.errors)
        return attrs


class AppointmentViewSet(mixins.CreateModelMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = AppointmentSerializer
    queryset = Appointment.objects.none()

    def get_queryset(self):
        from django.db.models import Q

        user = self.request.user
        return (
            Appointment.objects.filter(
                Q(patient=user) | Q(chamber__doctor__owner=user)
            ).order_by("-start")
            if user.is_authenticated
            else self.queryset
        )

    def perform_create(self, serializer):
        try:
            obj = create_booking(patient=self.request.user, data=serializer.validated_data)
        except (IntegrityError, ValidationError) as error:
            raise serializers.ValidationError(error.messages if isinstance(error, ValidationError) else "This slot is already booked.")
        serializer.instance = obj
        alert(obj.patient, "Your appointment request is pending chamber confirmation.")


class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contact
        fields = ["name", "email", "phone", "subject", "message"]


class ContactViewSet(mixins.CreateModelMixin, viewsets.GenericViewSet):
    permission_classes = [permissions.AllowAny]
    serializer_class = ContactSerializer

    def perform_create(self, serializer):
        from django.core.mail import mail_admins

        obj = serializer.save()
        mail_admins(
            "New website contact",
            f"Review contact message #{obj.pk} in administration.",
            fail_silently=True,
        )


class AccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "phone", "email"]
        read_only_fields = ["username", "email"]


class AccountViewSet(mixins.UpdateModelMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = AccountSerializer
    queryset = User.objects.none()

    def get_queryset(self):
        return User.objects.filter(pk=self.request.user.pk).order_by("pk")


class SubscriptionViewSet(
    public_resource(
        Subscription, ["id", "doctor", "plan", "starts", "expires"], search_fields=()
    )
):
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Subscription.objects.filter(doctor__owner=self.request.user).order_by(
            "-starts"
        )


class ReviewSerializer(serializers.ModelSerializer):
    doctor = serializers.PrimaryKeyRelatedField(queryset=Doctor.public())

    class Meta:
        model = Review
        fields = ["id", "doctor", "rating", "body"]


class ReviewViewSet(mixins.CreateModelMixin, viewsets.ReadOnlyModelViewSet):
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    serializer_class = ReviewSerializer
    queryset = Review.objects.filter(
        approved=True, doctor__status="approved", doctor__active=True
    ).order_by("pk")
    search_fields = ["body"]
    ordering_fields = ["id", "rating"]

    def perform_create(self, serializer):
        try:
            with transaction.atomic():
                serializer.save(patient=self.request.user, approved=False)
        except IntegrityError:
            raise serializers.ValidationError(
                {"doctor": "You have already reviewed this doctor."}
            )


router = DefaultRouter()
router.register("reviews", ReviewViewSet, "api-reviews")
router.register("doctors", DoctorViewSet, "api-doctor")
router.register("accounts", AccountViewSet)
router.register("appointments", AppointmentViewSet)
router.register("subscriptions", SubscriptionViewSet, "api-subscription")
router.register("contact", ContactViewSet, "api-contact")
for path, model, fields, qs, text_fields in [
    (
        "specialties",
        Specialty,
        ["id", "slug", "name", "name_bn", "description"],
        Specialty.objects.all(),
        ("name", "name_bn"),
    ),
    (
        "hospitals",
        Hospital,
        [
            "id",
            "slug",
            "name",
            "name_bn",
            "address",
            "location",
            "phone",
            "description",
            "verified",
        ],
        Hospital.objects.all(),
        ("name", "name_bn"),
    ),
    (
        "locations",
        Division,
        ["id", "slug", "name", "name_bn"],
        Division.objects.all(),
        ("name", "name_bn"),
    ),
    (
        "districts",
        District,
        ["id", "division", "name", "name_bn"],
        District.objects.all(),
        ("name", "name_bn"),
    ),
    (
        "upazilas",
        Upazila,
        ["id", "district", "name", "name_bn"],
        Upazila.objects.all(),
        ("name", "name_bn"),
    ),
    (
        "chambers",
        Chamber,
        ["id", "doctor", "name", "address", "fee", "phone"],
        Chamber.objects.filter(doctor__status="approved", doctor__active=True).order_by(
            "pk"
        ),
        ("name", "address"),
    ),
    *[
        (
            kind,
            Article,
            ["id", "slug", "name", "name_bn", "body", "description", "updated"],
            Article.objects.filter(kind=kind, published=True),
            ("name", "name_bn", "body"),
        )
        for kind in ("blog", "services")
    ],
]:
    router.register(
        path,
        public_resource(model, fields, qs, text_fields, path.title()),
        "api-" + path,
    )
