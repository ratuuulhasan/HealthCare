from concurrent.futures import ThreadPoolExecutor
from datetime import time
from threading import Barrier

from django.core.exceptions import ValidationError
from django.db import close_old_connections
from django.test import TransactionTestCase, skipUnlessDBFeature

from care.booking import create_booking
from care.models import Appointment
from directory.models import Chamber, Schedule
from tests.test_platform import PlatformTests


class ConcurrentBookingTests(TransactionTestCase):
    def setUp(self):
        PlatformTests.setUpTestData.__func__(type(self))

    @skipUnlessDBFeature("has_select_for_update")
    def test_simultaneous_requests_at_different_chambers(self):
        other = Chamber.objects.create(doctor=self.doctor, name="Other", address="Other")
        Schedule.objects.create(chamber=other, weekday=self.start.weekday(), opens=time(9), closes=time(12))
        barrier = Barrier(2)

        def attempt(chamber):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                create_booking(patient=self.patient, data={
                    "chamber": chamber, "start": self.start, "consultation": "In-Clinic Visit",
                    "visit": "New patient", "name": "Concurrent patient", "phone": "01700000000",
                })
                return "booked"
            except ValidationError:
                return "unavailable"
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(attempt, [self.chamber, other]))
        self.assertCountEqual(results, ["booked", "unavailable"])
        self.assertEqual(Appointment.objects.count(), 1)
