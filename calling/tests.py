from django.test import TestCase
from django.core.exceptions import ValidationError
from .models import CallLog, ConsentStatus, CallOutcome
from applicants.models import Applicant
from accounts.models import Profile
from django.contrib.auth.models import User


class CallLogModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="recruiter", password="pass")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.applicant = Applicant.objects.create(
            full_name="Amit Singh",
            email="amit@example.com",
            phone="+919876543212",
        )

    def test_call_log_creation(self):
        call = CallLog.objects.create(
            applicant=self.applicant,
            consent_status=ConsentStatus.GIVEN,
            consent_recorded_at=None,
            call_outcome=CallOutcome.INTERESTED,
            notes="Candidate interested in role",
            simulated_call=True,
        )
        self.assertEqual(call.applicant, self.applicant)
        self.assertEqual(call.consent_status, ConsentStatus.GIVEN)
        self.assertEqual(call.call_outcome, CallOutcome.INTERESTED)
        self.assertTrue(call.simulated_call)
        self.assertIsNotNone(call.called_at)

    def test_consent_status_choices(self):
        self.assertEqual(ConsentStatus.GIVEN, "GIVEN")
        self.assertEqual(ConsentStatus.NOT_GIVEN, "NOT_GIVEN")
        self.assertEqual(ConsentStatus.WITHDRAWN, "WITHDRAWN")

    def test_call_outcome_choices(self):
        self.assertEqual(CallOutcome.INTERESTED, "INTERESTED")
        self.assertEqual(CallOutcome.NOT_INTERESTED, "NOT_INTERESTED")
        self.assertEqual(CallOutcome.WRONG_NUMBER, "WRONG_NUMBER")
        self.assertEqual(CallOutcome.NO_ANSWER, "NO_ANSWER")
        self.assertEqual(CallOutcome.CALLBACK_REQUESTED, "CALLBACK_REQUESTED")
        self.assertEqual(CallOutcome.VOICEMAIL, "VOICEMAIL")

    def test_call_without_consent_rejected(self):
        with self.assertRaises(ValidationError):
            call = CallLog(
                applicant=self.applicant,
                consent_status=ConsentStatus.NOT_GIVEN,
                call_outcome=CallOutcome.INTERESTED,
                notes="Should not allow",
            )
            call.full_clean()

    def test_call_with_withdrawn_consent_rejected(self):
        with self.assertRaises(ValidationError):
            call = CallLog(
                applicant=self.applicant,
                consent_status=ConsentStatus.WITHDRAWN,
                call_outcome=CallOutcome.INTERESTED,
                notes="Should not allow",
            )
            call.full_clean()

    def test_call_log_str(self):
        call = CallLog.objects.create(
            applicant=self.applicant,
            consent_status=ConsentStatus.GIVEN,
            call_outcome=CallOutcome.NOT_INTERESTED,
        )
        self.assertIn("Amit Singh", str(call))
