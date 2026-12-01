from datetime import timedelta
from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone
from accounts.models import User
from care.models import Appointment, Review
from directory.models import (
    Chamber,
    District,
    Division,
    Doctor,
    Hospital,
    Schedule,
    Specialty,
    Upazila,
)
from directory.forms import ApplicationForm
from publishing.models import Article


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class PlatformTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.patient = User.objects.create_user(
            "patient", "patient@example.invalid", "Long-patient-pass-293"
        )
        cls.owner = User.objects.create_user(
            "doctor", "doctor@example.invalid", "Long-doctor-pass-293"
        )
        cls.staff = User.objects.create_superuser(
            "admin", "admin@example.invalid", "Long-staff-pass-293"
        )
        cls.div = Division.objects.create(name="Dhaka", slug="dhaka")
        cls.dist = District.objects.create(name="Dhaka", slug="dhaka", division=cls.div)
        cls.loc = Upazila.objects.create(
            name="Mirpur", slug="mirpur", district=cls.dist
        )
        cls.spec = Specialty.objects.create(
            name="Medicine", name_bn="মেডিসিন", slug="medicine"
        )
        cls.hospital = Hospital.objects.create(
            name="Test hospital", slug="hospital", location=cls.loc
        )
        cls.doctor = Doctor.objects.create(
            name="Test doctor",
            name_bn="পরীক্ষা",
            slug="পরীক্ষা",
            specialty=cls.spec,
            location=cls.loc,
            owner=cls.owner,
            status="approved",
            min_fee=100,
            consultation_types=["In-Clinic Visit"],
            hospital=cls.hospital,
        )
        cls.chamber = Chamber.objects.create(
            name="Test chamber", doctor=cls.doctor, address="Test", fee=100
        )
        cls.start = (timezone.localtime() + timedelta(days=2)).replace(
            hour=10, minute=0, second=0, microsecond=0
        )
        Schedule.objects.create(
            chamber=cls.chamber,
            weekday=cls.start.weekday(),
            opens="09:00",
            closes="12:00",
        )
        cls.pending = Doctor.objects.create(
            name="Hidden listing", slug="hidden", specialty=cls.spec
        )

    def test_public_routes(self):
        for path in [
            "/",
            "/doctors/",
            self.doctor.get_absolute_url(),
            "/doctor-registration/",
            "/specialties/",
            "/specialties/medicine/",
            "/hospitals/",
            "/hospitals/hospital/",
            "/blog/",
            "/services/",
            "/faq/",
            "/contact/",
            "/accounts/login/",
            "/accounts/signup/",
            "/sitemap.xml",
            "/robots.txt",
        ]:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(self.client.get("/doctor/hidden/").status_code, 404)

    def test_search_and_filters(self):
        for q in ["পরীক্ষা", "Medicine", "মেডিসিন", "Mirpur", "Test hospital"]:
            r = self.client.get(
                "/", {"q": q, "specialty": self.spec.pk, "min_fee": 80, "max_fee": 150}
            )
            self.assertEqual(r.context["page"].paginator.count, 1)
        for params in [
            {"max_fee": 10},
            {"district": "bad"},
            {"division": self.div.pk + 10},
        ]:
            self.assertEqual(
                self.client.get("/", params).context["page"].paginator.count, 0
            )

    def test_schedules(self):
        self.assertTrue(self.chamber.available(self.start))
        self.assertFalse(self.chamber.available(self.start.replace(hour=12)))
        Schedule.objects.create(
            chamber=self.chamber,
            weekday=self.start.weekday(),
            opens="22:00",
            closes="02:00",
        )
        self.assertTrue(
            self.chamber.available((self.start + timedelta(days=1)).replace(hour=1))
        )

    def test_appointments_and_ownership(self):
        self.client.force_login(self.patient)
        data = {
            "chamber": self.chamber.pk,
            "consultation": "In-Clinic Visit",
            "start": self.start.strftime("%Y-%m-%dT%H:%M"),
            "visit": "New patient",
            "name": "Patient",
            "phone": "01700000000",
        }
        url = self.doctor.get_absolute_url() + "book/"
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.client.post(url, data)
        self.assertEqual(Appointment.objects.count(), 1)
        obj = Appointment.objects.get()
        self.client.post(f"/appointments/{obj.pk}/confirmed/")
        obj.refresh_from_db()
        self.assertEqual(obj.status, "pending")
        self.client.force_login(self.owner)
        self.client.post(f"/appointments/{obj.pk}/confirmed/")
        obj.refresh_from_db()
        self.assertEqual(obj.status, "confirmed")

    def test_application_and_approval(self):
        data = {
            "name": "Applicant",
            "name_bn": "আবেদনকারী",
            "specialty": self.spec.pk,
            "location": self.loc.pk,
            "division": self.div.pk,
            "district": self.dist.pk,
            "phone": "01700000000",
            "consultation_types": ["Telehealth"],
            "chamber_name": "Sample",
            "address": "Example",
            "opens": "09:00",
            "closes": "12:00",
            "days": ["2"],
            "requested_plan": "basic",
            "registration_id": "TEST-001",
            "review_name": "Applicant",
            "review_email": "applicant@example.invalid",
            "consent": True,
        }
        self.assertEqual(
            self.client.post("/doctor-registration/", data).status_code, 302
        )
        obj = Doctor.objects.get(registration_id="TEST-001")
        self.assertFalse(Doctor.public().filter(pk=obj.pk).exists())
        self.assertFalse(ApplicationForm(data).is_valid())
        self.client.force_login(self.patient)
        self.assertEqual(
            self.client.post(f"/dashboard/moderate/{obj.pk}/approve/").status_code, 403
        )
        self.client.force_login(self.staff)
        self.assertContains(self.client.get("/dashboard/"), obj.name_bn)
        self.client.post(f"/dashboard/moderate/{obj.pk}/approve/")
        self.assertTrue(Doctor.public().filter(pk=obj.pk).exists())

    def test_reviews_and_favorites(self):
        self.client.force_login(self.patient)
        url = self.doctor.get_absolute_url()
        for _ in range(2):
            self.client.post(url + "review/", {"rating": 4, "body": "Test feedback"})
        self.assertEqual(Review.objects.count(), 1)
        self.assertNotContains(self.client.get(url), "Test feedback")
        self.client.post(url + "favorite/")
        self.assertContains(self.client.get("/dashboard/"), "পরীক্ষা")

    def test_api_boundaries(self):
        for key in (
            "doctors",
            "specialties",
            "hospitals",
            "locations",
            "chambers",
            "reviews",
            "blog",
            "services",
        ):
            self.assertEqual(self.client.get("/api/v1/" + key + "/").status_code, 200)
        result = self.client.get("/api/v1/doctors/").json()
        self.assertEqual(result["count"], 1)
        self.assertNotIn("registration_id", result["results"][0])
        self.assertIn(self.client.get("/api/v1/accounts/").status_code, (401, 403))
        self.client.force_login(self.patient)
        self.assertEqual(self.client.get("/api/v1/accounts/").json()["count"], 1)
        self.assertEqual(self.client.get("/dashboard/profile/").status_code, 404)

    def test_blog_visibility_and_contact(self):
        Article.objects.create(name="Draft", slug="draft", body="Draft", kind="blog")
        self.assertEqual(self.client.get("/blog/draft/").status_code, 404)
        Article.objects.update(published=True)
        self.assertEqual(self.client.get("/blog/draft/").status_code, 200)
        self.assertEqual(
            self.client.post(
                "/contact/",
                {
                    "name": "Test",
                    "email": "user@example.invalid",
                    "subject": "Hello",
                    "message": "Hi",
                },
            ).status_code,
            302,
        )

    def test_email_activation(self):
        self.client.post(
            "/accounts/signup/",
            {
                "username": "new",
                "email": "new@example.invalid",
                "password1": "Example-activation-492",
                "password2": "Example-activation-492",
            },
        )
        user = User.objects.get(username="new")
        self.assertFalse(user.is_active)
        self.client.get(mail.outbox[-1].body.split("8000")[-1])
        user.refresh_from_db()
        self.assertTrue(user.is_active)

    def test_slot_choices_remove_reserved_times(self):
        path = f"/chambers/{self.chamber.pk}/slots/"
        self.assertEqual(self.client.get(path, {"date": "bad"}).status_code, 400)
        day = self.start.date().isoformat()
        self.assertIn("10:00", self.client.get(path, {"date": day}).json()["slots"])
        Appointment.objects.create(
            patient=self.patient,
            chamber=self.chamber,
            start=self.start,
            name="Example",
            phone="01700000000",
            consultation="In-Clinic Visit",
            visit="New patient",
        )
        self.assertNotIn("10:00", self.client.get(path, {"date": day}).json()["slots"])

    def test_profile_edits_stay_pending_and_merge_changed_fields(self):
        from django.forms.models import model_to_dict
        from directory.models import ProfileChange
        from directory.views import EditForm

        self.client.force_login(self.owner)
        data = model_to_dict(self.doctor, fields=EditForm.Meta.fields)
        data = {key: val for key, val in data.items() if val is not None}
        data["degrees"] = "Edited degree"
        self.client.post("/dashboard/profile/", data)
        change = ProfileChange.objects.get()
        self.doctor.refresh_from_db()
        self.assertFalse(self.doctor.degrees)
        Doctor.objects.filter(pk=self.doctor.pk).update(
            about="Parallel editorial update"
        )
        self.client.force_login(self.staff)
        self.client.post(f"/dashboard/moderate/{change.pk}/accept-change/")
        self.doctor.refresh_from_db()
        self.assertEqual(self.doctor.degrees, "Edited degree")
        self.assertEqual(self.doctor.about, "Parallel editorial update")

    def test_claim_needs_staff_decision(self):
        from directory.models import OwnershipClaim

        obj = Doctor.objects.create(
            name="Claimable", slug="claimable", specialty=self.spec, status="approved"
        )
        self.client.force_login(self.patient)
        self.client.post(
            "/doctor/claimable/claim/",
            {"registration_number": "TEST-REG", "evidence": "Sample evidence"},
        )
        claim = OwnershipClaim.objects.get()
        decision = f"/dashboard/claims/{claim.pk}/approve/"
        self.assertEqual(self.client.post(decision).status_code, 403)
        self.client.force_login(self.staff)
        self.client.post(decision)
        obj.refresh_from_db()
        self.assertEqual(obj.owner, self.patient)
        self.assertFalse(obj.verified)

    def test_paid_visibility_requires_settlement_and_expires(self):
        from billing.models import Payment, Plan, Subscription
        from directory.search import search

        now = timezone.now()
        sub = Subscription.objects.create(
            doctor=self.doctor,
            plan=Plan.objects.get(code="pro"),
            starts=now,
            expires=now + timedelta(days=30),
        )
        pay = Payment.objects.create(
            subscription=sub, reference="LOCAL-TEST", amount=1000
        )
        self.assertFalse(search({}).get(pk=self.doctor.pk).paid_featured)
        pay.status = "settled"
        pay.save()
        self.assertTrue(search({}).get(pk=self.doctor.pk).paid_featured)
        Subscription.objects.filter(pk=sub.pk).update(expires=now)
        self.assertFalse(search({}).get(pk=self.doctor.pk).paid_featured)

    def test_integrated_signup_keeps_application_private(self):
        from directory.models import Doctor

        data = {
            "name": "Doctor application",
            "name_bn": "নমুনা",
            "specialty": self.spec.pk,
            "location": self.loc.pk,
            "division": self.div.pk,
            "district": self.dist.pk,
            "phone": "01700000000",
            "consultation_types": ["Telehealth"],
            "chamber_name": "Test",
            "address": "Test address",
            "opens": "09:00",
            "closes": "12:00",
            "days": ["1"],
            "requested_plan": "basic",
            "registration_id": "INTEGRATED",
            "review_name": "Example",
            "review_email": "review@example.invalid",
            "consent": True,
            "create_account": "on",
            "account-username": "applicant",
            "account-email": "applicant@example.invalid",
            "account-password1": "Example-signup-432",
            "account-password2": "Example-signup-432",
        }
        response = self.client.post("/doctor-registration/", data)
        self.assertEqual(response.status_code, 302)
        doctor = Doctor.objects.get(registration_id="INTEGRATED")
        self.assertEqual(doctor.owner.username, "applicant")
        self.assertFalse(doctor.owner.is_active)
        self.assertEqual(doctor.status, "pending")

    def test_api_review_waits_for_moderation(self):
        self.client.force_login(self.patient)
        data = {"doctor": self.doctor.pk, "rating": 4, "body": "Example feedback"}
        response = self.client.post("/api/v1/reviews/", data)
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(self.client.post("/api/v1/reviews/", data).status_code, 400)
        self.assertEqual(self.client.get("/api/v1/reviews/").json()["count"], 0)
        Review.objects.update(approved=True)
        self.assertEqual(self.client.get("/api/v1/reviews/").json()["count"], 1)

    def test_additional_specialty_is_discoverable(self):
        other = Specialty.objects.create(name="Second specialty", slug="second")
        self.doctor.additional_specialties.add(other)
        response = self.client.get("/", {"specialty": other.pk})
        self.assertEqual(response.context["page"].paginator.count, 1)
        self.assertEqual(response.context["specialties"].get(pk=other.pk).total, 1)
        self.assertContains(
            self.client.get("/specialties/second/"), self.doctor.name_bn
        )

    def test_billing_review_requires_permission_and_matching_receipt(self):
        from billing.models import Payment, Plan, PlanRequest, Subscription

        plan = Plan.objects.get(code="standard")
        plan.monthly_bdt = 500
        plan.save()
        req = PlanRequest.objects.create(doctor=self.doctor, plan=plan, months=2)
        path = f"/operations/billing-requests/{req.pk}/"
        payload = {
            "decision": "process",
            "reference": "TEST-ONLY",
            "amount": "999",
            "verified": "on",
        }
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post(path, payload).status_code, 403)
        self.client.force_login(self.staff)
        self.client.post(path, payload)
        self.assertEqual(Subscription.objects.count(), 0)
        payload["amount"] = "1000"
        self.assertEqual(self.client.post(path, payload).status_code, 302)
        self.client.post(path, payload)
        self.assertEqual(Payment.objects.count(), 1)
        renewal = PlanRequest.objects.create(doctor=self.doctor, plan=plan, months=2)
        path = f"/operations/billing-requests/{renewal.pk}/"
        self.client.post(path, payload)
        self.assertEqual(Subscription.objects.count(), 1)
        payload["reference"] = "SECOND-TEST-ONLY"
        self.client.post(path, payload)
        first, second = Subscription.objects.order_by("starts")
        self.assertEqual(first.expires, second.starts)
        self.assertEqual(Subscription.active().count(), 1)

    def test_legacy_pages_and_directory_destinations(self):
        self.assertRedirects(
            self.client.get("/your-doctor/"), "/specialties/", status_code=301
        )
        for path in (
            "/general-pediatrics/",
            "/insurances-accepted/",
            "/shop/",
            "/cart/",
            "/checkout/",
        ):
            self.assertEqual(self.client.get(path).status_code, 200, path)

    def test_newsletter_opt_in_and_unsubscribe(self):
        from publishing.models import Subscriber
        from urllib.parse import urlsplit

        self.client.post("/newsletter/", {"email": "subscriber@example.invalid"})
        subscriber = Subscriber.objects.get()
        self.assertFalse(subscriber.active)
        links = [
            urlsplit(line.split(" ", 1)[1]).path
            for line in mail.outbox[-1].body.splitlines()
        ]
        self.client.post(links[0])
        subscriber.refresh_from_db()
        self.assertTrue(subscriber.active)
        self.client.post(links[1])
        subscriber.refresh_from_db()
        self.assertFalse(subscriber.active)

    def test_closure_blocks_booking_and_slot_selection(self):
        from directory.models import Closure
        from care.forms import BookingForm

        Closure.objects.create(chamber=self.chamber, date=self.start.date())
        self.assertFalse(self.chamber.available(self.start))
        response = self.client.get(
            f"/chambers/{self.chamber.pk}/slots/",
            {"date": self.start.date().isoformat()},
        )
        self.assertEqual(response.json(), {"slots": []})
        form = BookingForm(
            {
                "chamber": self.chamber.pk,
                "consultation": "In-Clinic Visit",
                "visit": "New patient",
                "name": "Test",
                "phone": "01700000000",
                "start": self.start,
            },
            doctor=self.doctor,
        )
        self.assertFalse(form.is_valid())

    def test_plan_cart_registration_and_checkout(self):
        from billing.models import PlanRequest

        self.client.post("/cart/", {"plan": "standard"})
        self.assertContains(self.client.get("/cart/"), "Standard")
        self.assertRedirects(self.client.post("/checkout/"), "/doctor-registration/")
        self.assertEqual(
            self.client.get("/doctor-registration/")
            .context["form"]
            .initial["requested_plan"],
            "standard",
        )
        self.client.force_login(self.owner)
        self.client.post("/checkout/")
        self.assertEqual(PlanRequest.objects.get().plan.code, "standard")
        self.assertContains(self.client.get("/cart/"), "empty")

    def test_hospital_counts_include_chambers_without_duplicates(self):
        from directory.views import hospital_directory
        other = Hospital.objects.create(name="Other hospital", slug="other-hospital")
        for hospital in (self.hospital, other, other):
            Chamber.objects.create(doctor=self.doctor, hospital=hospital, name="Extra", address="Dhaka")
        Chamber.objects.create(doctor=self.pending, hospital=other, name="Pending", address="Dhaka")
        self.assertEqual(hospital_directory().get(pk=self.hospital.pk).total, 1)
        self.assertEqual(hospital_directory().get(pk=other.pk).total, 1)
        response = self.client.get("/hospitals/other-hospital/")
        self.assertEqual(response.context["page"].paginator.count, 1)
        self.assertEqual(list(response.context["doctors"]), [self.doctor])

    def test_hospital_pagination_retains_filters(self):
        for index in range(13):
            Hospital.objects.create(name=f"Clinic {index}", slug=f"clinic-{index}")
        response = self.client.get("/hospitals/", {"q": "Clinic", "page": "2"})
        self.assertEqual(response.context["page"].paginator.count, 13)
        self.assertEqual(len(response.context["items"]), 1)
        self.assertContains(response, "q=Clinic")
