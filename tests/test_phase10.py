from datetime import time, timedelta
from decimal import Decimal
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.forms.models import model_to_dict
from django.test import TestCase, override_settings
from django.utils import timezone

from tests.test_platform import PlatformTests
from billing.bkash import GatewayError, begin, complete
from billing.models import BkashCheckout, Payment, Plan, PlanRequest, Subscription
from billing.reconciliation import add_months, reconcile
from care.booking import covers_slot, create_booking
from care.models import Appointment
from directory.models import Chamber, Closure, ProfileChange, Schedule, Specialty
from directory.views import EditForm


class Phase10Tests(TestCase):
    @classmethod
    def setUpTestData(cls):
        PlatformTests.setUpTestData.__func__(cls)

    def payload(self, chamber=None):
        return dict(chamber=chamber or self.chamber, start=self.start,
                    consultation="In-Clinic Visit", visit="New patient", name="Patient",
                    phone="01700000000", message="")

    def test_entire_slot_and_midnight_closure(self):
        Schedule.objects.filter(chamber=self.chamber).update(closes=time(10, 15))
        self.assertFalse(covers_slot(self.chamber, self.start))
        Schedule.objects.filter(chamber=self.chamber).update(closes=time(10, 30))
        self.assertTrue(covers_slot(self.chamber, self.start))
        Schedule.objects.filter(chamber=self.chamber).update(opens=time(23), closes=time(1))
        late = self.start.replace(hour=23, minute=30)
        self.assertTrue(covers_slot(self.chamber, late))
        Closure.objects.create(chamber=self.chamber, date=late.date() + timedelta(days=1))
        self.assertTrue(covers_slot(self.chamber, late))
        self.assertFalse(covers_slot(self.chamber, late + timedelta(minutes=30)))

    def test_cross_chamber_booking_and_cancelled_slot(self):
        other = Chamber.objects.create(doctor=self.doctor, name="Other", address="Other")
        Schedule.objects.create(chamber=other, weekday=self.start.weekday(), opens=time(9), closes=time(12))
        first = create_booking(patient=self.patient, data=self.payload())
        with self.assertRaises(ValidationError):
            create_booking(patient=self.patient, data=self.payload(other))
        self.client.force_login(self.patient)
        response = self.client.post("/api/v1/appointments/", {**self.payload(other), "chamber": other.pk, "start": self.start.isoformat()})
        self.assertEqual(response.status_code, 400)
        first.status = "cancelled"
        first.save()
        create_booking(patient=self.patient, data=self.payload(other))
        self.assertEqual(Appointment.objects.count(), 2)

    def test_additional_specialties_wait_for_moderation(self):
        extra = Specialty.objects.create(name="Extra", slug="extra")
        data = model_to_dict(self.doctor, fields=EditForm.Meta.fields)
        data["additional_specialties"] = [extra.pk]
        self.client.force_login(self.owner)
        data = {k: v for k, v in data.items() if v is not None}
        response = self.client.post("/dashboard/profile/", data)
        self.assertEqual(response.status_code, 302)
        change = ProfileChange.objects.get(doctor=self.doctor)
        self.assertEqual(change.changes["additional_specialties"], [extra.pk])
        self.assertFalse(self.doctor.additional_specialties.exists())
        self.client.force_login(self.staff)
        self.client.post(f"/dashboard/moderate/{change.pk}/accept-change/")
        self.assertEqual(list(self.doctor.additional_specialties.all()), [extra])

    def test_schedule_cannot_close_booked_visit(self):
        create_booking(patient=self.patient, data=self.payload())
        schedule = self.chamber.schedules.get()
        self.client.force_login(self.owner)
        response = self.client.post(f"/dashboard/chambers/{self.chamber.pk}/", {
            "name": self.chamber.name, "address": self.chamber.address, "fee": 100,
            "schedules-TOTAL_FORMS": 1, "schedules-INITIAL_FORMS": 1,
            "schedules-0-id": schedule.pk, "schedules-0-chamber": self.chamber.pk,
            "schedules-0-weekday": schedule.weekday, "schedules-0-opens": "09:00",
            "schedules-0-closes": "10:15", "closures-TOTAL_FORMS": 0, "closures-INITIAL_FORMS": 0,
        })
        self.assertContains(response, "This schedule would close an existing appointment")
        schedule.refresh_from_db()
        self.assertEqual(schedule.closes, time(12))

    def test_upgrade_is_immediate_and_carries_remaining_term(self):
        standard, pro = Plan.objects.get(code="standard"), Plan.objects.get(code="pro")
        pro.monthly_bdt = 1000
        pro.save()
        now = timezone.now()
        old = Subscription.objects.create(doctor=self.doctor, plan=standard, starts=now - timedelta(days=5), expires=now + timedelta(days=20))
        Payment.objects.create(subscription=old, reference="OLD", amount=500, status="settled")
        req = PlanRequest.objects.create(doctor=self.doctor, plan=pro, months=1)
        reconcile(req.pk, self.staff, dict(decision="process", verified=True, reference="UPGRADE", amount=Decimal("1000")))
        req.refresh_from_db()
        self.assertLess(abs(req.subscription.starts - now), timedelta(seconds=5))
        self.assertEqual(req.subscription.expires, add_months(old.expires, 1))
        self.assertEqual(list(Subscription.active().values_list("plan__code", flat=True)), ["pro"])

    def checkout(self):
        plan = Plan.objects.get(code="standard")
        plan.monthly_bdt = 500
        plan.save()
        req = PlanRequest.objects.create(doctor=self.doctor, plan=plan, months=1)
        return BkashCheckout.objects.create(request=req, amount=500, payment_id="test-payment")

    def response(self, checkout, **changes):
        return dict(statusCode="0000", transactionStatus="Completed", paymentID=checkout.payment_id,
                    currency="BDT", amount="500.00", merchantInvoiceNumber=f"BD-{checkout.token.hex}", trxID="TEST-BKASH", **changes)

    @patch("billing.bkash.headers", return_value={})
    @patch("billing.bkash.post")
    def test_bkash_verified_once_and_callback_get_cannot_settle(self, post, headers):
        checkout = self.checkout()
        post.return_value = self.response(checkout)
        self.client.force_login(self.owner)
        url = f"/billing/bkash/{checkout.token}/return/"
        self.assertEqual(self.client.get(url + "?status=success&paymentID=fake").status_code, 200)
        self.assertFalse(Payment.objects.exists())
        self.assertEqual(self.client.post(url).status_code, 200)
        complete(checkout.token, self.owner)
        self.assertEqual(Payment.objects.count(), 1)
        self.assertEqual(post.call_count, 1)

    @patch("billing.bkash.headers", return_value={})
    @patch("billing.bkash.post")
    def test_bkash_mismatch_and_timeout_recovery(self, post, headers):
        checkout = self.checkout()
        bad = self.response(checkout)
        bad["amount"] = "1.00"
        post.return_value = bad
        with self.assertRaises(GatewayError):
            complete(checkout.token, self.owner)
        self.assertFalse(Payment.objects.exists())
        post.side_effect = [{"transactionStatus": "Initiated"}, GatewayError("timeout"), self.response(checkout)]
        complete(checkout.token, self.owner)
        self.assertEqual(Payment.objects.count(), 1)

    @patch("billing.bkash.headers", return_value={})
    @patch("billing.bkash.post")
    def test_bkash_rejects_wrong_receipt_identity(self, post, headers):
        checkout = self.checkout()
        for field, value in [("paymentID", "other"), ("currency", "USD"),
                             ("merchantInvoiceNumber", "other"), ("trxID", ""),
                             ("transactionStatus", "Cancelled")]:
            with self.subTest(field=field):
                result = self.response(checkout)
                result[field] = value
                post.return_value = result
                with self.assertRaises(GatewayError):
                    complete(checkout.token, self.owner)
                self.assertFalse(Payment.objects.exists())

    def test_bkash_return_is_owner_only(self):
        checkout = self.checkout()
        self.client.force_login(self.patient)
        self.assertEqual(self.client.post(f"/billing/bkash/{checkout.token}/return/").status_code, 404)

    @override_settings(BKASH_ENABLED=True, BKASH_APP_KEY="test", BKASH_APP_SECRET="test",
                       BKASH_USERNAME="test", BKASH_PASSWORD="test", BKASH_CALLBACK_ORIGIN="https://example.invalid")
    @patch("billing.bkash.headers", return_value={})
    @patch("billing.bkash.post")
    def test_bkash_create_uses_server_price_and_reuses_checkout(self, post, headers):
        checkout = self.checkout()
        checkout.payment_id = None
        checkout.save()
        post.return_value = {"statusCode": "0000", "paymentID": "new-test-id", "bkashURL": "https://sandbox.bka.sh/checkout"}
        begin(checkout.request_id, self.owner)
        begin(checkout.request_id, self.owner)
        self.assertEqual(post.call_count, 1)
        self.assertEqual(post.call_args.args[1]["amount"], "500.00")

    @override_settings(BKASH_ENABLED=False)
    def test_disabled_bkash_fails_without_creating_payment(self):
        checkout = self.checkout()
        self.client.force_login(self.owner)
        response = self.client.post(f"/billing/bkash/{checkout.token}/return/")
        self.assertContains(response, "not configured")
        self.assertFalse(Payment.objects.exists())
