from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from directory.forms import phone_validator
from .models import Appointment, Review


class BookingForm(forms.ModelForm):
    phone = forms.CharField(validators=[phone_validator])
    start = forms.DateTimeField(
        label="Date and time (Bangladesh)",
        widget=forms.DateTimeInput(attrs={"type": "datetime-local", "step": "1800"}),
    )
    consultation = forms.ChoiceField()

    class Meta:
        model = Appointment
        fields = [
            "chamber",
            "consultation",
            "visit",
            "start",
            "name",
            "phone",
            "message",
        ]

    def __init__(self, *args, doctor, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["chamber"].queryset = doctor.chambers.all()
        self.fields["consultation"].choices = [
            (x, x) for x in doctor.consultation_types
        ]

    def clean(self):
        data = super().clean()
        start, chamber = data.get("start"), data.get("chamber")
        if start and chamber:
            if (
                start <= timezone.now()
                or start.minute not in (0, 30)
                or start.second
                or start.microsecond
            ):
                raise ValidationError("Select a future half-hour slot.")
            if not chamber.available(start):
                raise ValidationError("The chamber is closed at this time.")
            if (
                Appointment.objects.filter(chamber=chamber, start=start)
                .exclude(status="cancelled")
                .exists()
            ):
                raise ValidationError("That slot is already booked.")
        return data


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ["rating", "body"]
