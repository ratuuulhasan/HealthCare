from django.test import TestCase, override_settings
from django.template.loader import render_to_string

from care.models import Appointment
from directory.models import Hospital
from directory.search import search
from tests.test_platform import PlatformTests


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class ReviewRegressionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        PlatformTests.setUpTestData.__func__(cls)

    def test_booking_api_returns_saved_id_status_and_fee(self):
        self.client.force_login(self.patient)
        response = self.client.post("/api/v1/appointments/", {
            "chamber": self.chamber.pk, "start": self.start.isoformat(),
            "consultation": "In-Clinic Visit", "visit": "New patient",
            "name": "Test patient", "phone": "01700000000",
        })
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data["id"], Appointment.objects.get().pk)
        self.assertEqual(data["status"], "pending")
        self.assertEqual(data["fee"], 100)

    def test_keyword_search_includes_chamber_hospital(self):
        hospital = Hospital.objects.create(name="Unique chamber hospital", slug="unique-chamber")
        self.chamber.hospital = hospital
        self.chamber.save()
        self.assertEqual(list(search({"q": "Unique chamber hospital"})), [self.doctor])

    def test_card_always_explains_booking_availability(self):
        html = render_to_string("directory/card.html", {"d": self.doctor})
        self.assertIn('#booking', html)
        self.assertNotIn('booking-unavailable', html)
        self.chamber.schedules.all().delete()
        html = render_to_string("directory/card.html", {"d": self.doctor})
        self.assertNotIn('#booking', html)
        self.assertIn('booking-unavailable', html)
        self.assertIn('aria-disabled="true"', html)
        self.assertIn(self.doctor.get_absolute_url(), html)

    def test_card_shows_fee_range_without_empty_qualifications(self):
        self.doctor.min_fee, self.doctor.max_fee, self.doctor.degrees = 0, 500, ""
        html = render_to_string("directory/card.html", {"d": self.doctor})
        self.assertIn("ফি ৳0 – ৳500", html)
        self.assertNotIn('class="credentials"', html)
