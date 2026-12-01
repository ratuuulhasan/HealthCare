from io import StringIO
from django.core.management import call_command
from django.test import TestCase
from directory.models import Doctor
from care.models import Appointment
from tests.test_platform import PlatformTests


class ProfileRedesignTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        PlatformTests.setUpTestData.__func__(cls)

    def test_profile_sections_and_qr_download(self):
        response = self.client.get(self.doctor.get_absolute_url())
        for marker in ['profile-summary', 'profile-portrait', 'profile-qa', 'data-profile-copy', 'data-profile-print', 'id="booking"']:
            self.assertContains(response, marker)
        qr = self.client.get(self.doctor.get_absolute_url() + 'qr/?download=1')
        self.assertEqual(qr.status_code, 200)
        self.assertEqual(qr['Content-Type'], 'image/png')
        self.assertTrue(qr.content.startswith(b'\x89PNG'))
        self.assertIn('attachment', qr['Content-Disposition'])
        self.assertEqual(self.client.get(self.pending.get_absolute_url() + 'qr/').status_code, 404)

    def test_demo_removal_defaults_to_preview_and_preserves_real_profiles(self):
        self.pending.is_demo = True
        self.pending.save()
        call_command('manage_demo', 'remove', stdout=StringIO())
        self.assertTrue(Doctor.objects.filter(pk=self.pending.pk).exists())
        call_command('manage_demo', 'remove', apply=True, stdout=StringIO())
        self.assertFalse(Doctor.objects.filter(pk=self.pending.pk).exists())
        self.assertTrue(Doctor.objects.filter(pk=self.doctor.pk).exists())

    def test_linked_demo_is_archived_not_destructively_deleted(self):
        self.doctor.is_demo = True
        self.doctor.save()
        appointment = Appointment.objects.create(patient=self.patient, chamber=self.chamber,
            start=self.start, consultation='In-Clinic Visit', visit='New patient', name='Test', phone='01700000000', fee=100)
        call_command('manage_demo', 'remove', apply=True, stdout=StringIO())
        self.doctor.refresh_from_db()
        self.assertFalse(self.doctor.active)
        self.assertTrue(Appointment.objects.filter(pk=appointment.pk).exists())

    def test_demo_profile_hides_real_contact_and_cannot_be_claimed(self):
        self.doctor.is_demo = True
        self.doctor.phone = '01700000000'
        self.doctor.save()
        self.client.force_login(self.patient)
        response = self.client.get(self.doctor.get_absolute_url())
        self.assertContains(response, 'demo-notice')
        self.assertNotContains(response, 'tel:01700000000')
        self.assertEqual(self.client.get(self.doctor.get_absolute_url() + 'claim/').status_code, 404)
