from django.test import TestCase, Client
from django.urls import reverse
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.contrib.auth.models import User

from accounts.models import Profile
from applicants.models import Applicant, Application
from jobs.models import JobPosting
from .models import CallLog, ConsentStatus, CallOutcome


class CallLogModelTest(TestCase):
    """Tests for CallLog model fields, choices, and constraints."""

    def setUp(self):
        self.user = User.objects.create_user(username="recruiter", password="TestPass123!")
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
            consent_recorded_at=timezone.now(),
            call_outcome=CallOutcome.ANSWERED,
            notes="Candidate interested in role",
            simulated_call=True,
            call_duration_seconds=120,
        )
        self.assertEqual(call.applicant, self.applicant)
        self.assertEqual(call.consent_status, ConsentStatus.GIVEN)
        self.assertEqual(call.call_outcome, CallOutcome.ANSWERED)
        self.assertTrue(call.simulated_call)
        self.assertEqual(call.call_duration_seconds, 120)
        self.assertIsNotNone(call.called_at)

    def test_consent_status_choices(self):
        self.assertEqual(ConsentStatus.GIVEN, "GIVEN")
        self.assertEqual(ConsentStatus.NOT_GIVEN, "NOT_GIVEN")
        self.assertEqual(ConsentStatus.WITHDRAWN, "WITHDRAWN")

    def test_call_outcome_choices(self):
        self.assertEqual(CallOutcome.ANSWERED, "ANSWERED")
        self.assertEqual(CallOutcome.NO_ANSWER, "NO_ANSWER")
        self.assertEqual(CallOutcome.BUSY, "BUSY")
        self.assertEqual(CallOutcome.INVALID_NUMBER, "INVALID_NUMBER")
        self.assertEqual(CallOutcome.CALLBACK_REQUESTED, "CALLBACK_REQUESTED")
        self.assertEqual(CallOutcome.INTERESTED, "INTERESTED")
        self.assertEqual(CallOutcome.NOT_INTERESTED, "NOT_INTERESTED")

    def test_call_without_consent_rejected(self):
        """Call outcome cannot be recorded without valid consent."""
        with self.assertRaises(ValidationError):
            call = CallLog(
                applicant=self.applicant,
                consent_status=ConsentStatus.NOT_GIVEN,
                call_outcome=CallOutcome.INTERESTED,
                notes="Should not allow",
            )
            call.full_clean()

    def test_call_with_withdrawn_consent_rejected(self):
        """Call outcome cannot be recorded when consent is withdrawn."""
        with self.assertRaises(ValidationError):
            call = CallLog(
                applicant=self.applicant,
                consent_status=ConsentStatus.WITHDRAWN,
                call_outcome=CallOutcome.INTERESTED,
                notes="Should not allow",
            )
            call.full_clean()

    def test_call_with_valid_consent_allowed(self):
        """Call outcome can be recorded when consent is given."""
        call = CallLog(
            applicant=self.applicant,
            consent_status=ConsentStatus.GIVEN,
            consent_recorded_at=timezone.now(),
            call_outcome=CallOutcome.ANSWERED,
            notes="Valid consent call",
            simulated_call=True,
        )
        call.full_clean()  # Should not raise

    def test_call_log_str(self):
        call = CallLog.objects.create(
            applicant=self.applicant,
            consent_status=ConsentStatus.GIVEN,
            call_outcome=CallOutcome.NOT_INTERESTED,
        )
        self.assertIn("Amit Singh", str(call))

    def test_call_log_default_simulated_call(self):
        """All call logs are simulated by default."""
        call = CallLog.objects.create(
            applicant=self.applicant,
            consent_status=ConsentStatus.GIVEN,
        )
        self.assertTrue(call.simulated_call)


class CallLogFrequencyTest(TestCase):
    """Tests for call frequency restrictions."""

    def setUp(self):
        self.user = User.objects.create_user(username="recruiter2", password="TestPass123!")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.applicant = Applicant.objects.create(
            full_name="Freq Test",
            email="freq@example.com",
            phone="+919876543213",
        )
        # Give consent
        CallLog.objects.create(
            applicant=self.applicant,
            consent_status=ConsentStatus.GIVEN,
            consent_recorded_at=timezone.now(),
            simulated_call=True,
        )

    def test_max_calls_per_day_restriction(self):
        """Cannot make more than MAX_CALLS_PER_DAY calls per day."""
        today = timezone.now().date()
        for i in range(CallLog.MAX_CALLS_PER_DAY):
            CallLog.objects.create(
                applicant=self.applicant,
                consent_status=ConsentStatus.GIVEN,
                consent_recorded_at=timezone.now(),
                call_outcome=CallOutcome.NO_ANSWER,
                called_at=timezone.now(),
                simulated_call=True,
            )

        # Attempt to create another call today - should fail clean()
        with self.assertRaises(ValidationError):
            call = CallLog(
                applicant=self.applicant,
                consent_status=ConsentStatus.GIVEN,
                consent_recorded_at=timezone.now(),
                call_outcome=CallOutcome.ANSWERED,
                simulated_call=True,
            )
            call.full_clean()

    def test_min_hours_between_calls_restriction(self):
        """Must wait MIN_HOURS_BETWEEN_CALLS between calls."""
        # Create a recent call
        CallLog.objects.create(
            applicant=self.applicant,
            consent_status=ConsentStatus.GIVEN,
            consent_recorded_at=timezone.now(),
            call_outcome=CallOutcome.NO_ANSWER,
            called_at=timezone.now(),
            simulated_call=True,
        )

        # Attempt to create another call immediately - should fail clean()
        with self.assertRaises(ValidationError):
            call = CallLog(
                applicant=self.applicant,
                consent_status=ConsentStatus.GIVEN,
                consent_recorded_at=timezone.now(),
                call_outcome=CallOutcome.ANSWERED,
                simulated_call=True,
            )
            call.full_clean()


class CallLogConsentOptOutTest(TestCase):
    """Tests for consent and opt-out functionality."""

    def setUp(self):
        self.user = User.objects.create_user(username="recruiter3", password="TestPass123!")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.applicant = Applicant.objects.create(
            full_name="Consent Test",
            email="consent@example.com",
            phone="+919876543214",
        )

    def test_opt_out_recorded(self):
        """Opt-out timestamp is recorded correctly."""
        opt_out_time = timezone.now()
        call = CallLog.objects.create(
            applicant=self.applicant,
            consent_status=ConsentStatus.WITHDRAWN,
            opt_out_at=opt_out_time,
            notes="Customer requested opt-out",
            simulated_call=True,
        )
        self.assertEqual(call.opt_out_at, opt_out_time)
        self.assertEqual(call.consent_status, ConsentStatus.WITHDRAWN)

    def test_can_be_called_with_consent(self):
        """Applicant with valid consent can be called."""
        CallLog.objects.create(
            applicant=self.applicant,
            consent_status=ConsentStatus.GIVEN,
            consent_recorded_at=timezone.now(),
            simulated_call=True,
        )
        can_call, reason = self.applicant.call_logs.first().can_be_called() if hasattr(self.applicant.call_logs.first(), 'can_be_called') else (True, "")
        # Use the model method on a fresh instance
        latest = CallLog.objects.filter(applicant=self.applicant).order_by("-called_at").first()
        can_call, reason = latest.can_be_called()
        self.assertTrue(can_call)

    def test_can_be_called_without_consent(self):
        """Applicant without consent cannot be called."""
        latest = CallLog.objects.create(
            applicant=self.applicant,
            consent_status=ConsentStatus.NOT_GIVEN,
            simulated_call=True,
        )
        can_call, reason = latest.can_be_called()
        self.assertFalse(can_call)
        self.assertIn("Consent", reason)

    def test_can_be_called_after_withdrawal(self):
        """Applicant with withdrawn consent cannot be called."""
        latest = CallLog.objects.create(
            applicant=self.applicant,
            consent_status=ConsentStatus.WITHDRAWN,
            opt_out_at=timezone.now(),
            simulated_call=True,
        )
        can_call, reason = latest.can_be_called()
        self.assertFalse(can_call)


class CallingViewTest(TestCase):
    """Tests for calling views."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="calluser", password="TestPass123!")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.client.login(username="calluser", password="TestPass123!")

        # Create a shortlisted applicant (application with shortlist_priority > 0)
        self.user2 = User.objects.create_user(username="emp", password="pass")
        self.profile2 = Profile.objects.create(user=self.user2, role=Profile.Role.EMPLOYER)
        self.job = JobPosting.objects.create(
            title="Dev Role",
            description="Dev work",
            department="Engineering",
            location="Bangalore",
            created_by=self.profile2,
        )
        self.applicant = Applicant.objects.create(
            full_name="Calling Test",
            email="calling@example.com",
            phone="+919876543215",
            location="Bangalore",
        )
        self.application = Application.objects.create(
            applicant=self.applicant,
            job=self.job,
            application_status=Application.ApplicationStatus.APPLIED,
            shortlist_priority=5,
        )

    def test_calling_dashboard_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("calling:calling_dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_calling_dashboard_view(self):
        response = self.client.get(reverse("calling:calling_dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "calling/calling_dashboard.html")
        self.assertContains(response, "Calling Test")

    def test_record_consent_get(self):
        response = self.client.get(reverse("calling:record_consent", kwargs={"applicant_pk": self.applicant.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "calling/consent_form.html")

    def test_record_consent_post_valid(self):
        response = self.client.post(
            reverse("calling:record_consent", kwargs={"applicant_pk": self.applicant.pk}),
            {
                "consent_status": ConsentStatus.GIVEN,
                "consent_recorded_at": timezone.now().strftime("%Y-%m-%dT%H:%M"),
                "notes": "Customer gave verbal consent",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            CallLog.objects.filter(
                applicant=self.applicant,
                consent_status=ConsentStatus.GIVEN,
            ).exists()
        )

    def test_record_opt_out_post_valid(self):
        response = self.client.post(
            reverse("calling:record_opt_out", kwargs={"applicant_pk": self.applicant.pk}),
            {
                "opt_out_at": timezone.now().strftime("%Y-%m-%dT%H:%M"),
                "notes": "Customer requested opt-out",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            CallLog.objects.filter(
                applicant=self.applicant,
                consent_status=ConsentStatus.WITHDRAWN,
                opt_out_at__isnull=False,
            ).exists()
        )

    def test_simulate_call_without_consent_redirects(self):
        """Simulating a call without consent should redirect with error."""
        response = self.client.get(
            reverse("calling:simulate_call", kwargs={"applicant_pk": self.applicant.pk})
        )
        self.assertEqual(response.status_code, 302)  # Redirects to dashboard with error

    def test_simulate_call_with_consent(self):
        """Simulating a call with valid consent works."""
        # First give consent
        CallLog.objects.create(
            applicant=self.applicant,
            consent_status=ConsentStatus.GIVEN,
            consent_recorded_at=timezone.now(),
            simulated_call=True,
        )
        response = self.client.get(
            reverse("calling:simulate_call", kwargs={"applicant_pk": self.applicant.pk})
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "calling/simulate_call.html")

    def test_simulate_call_post_valid(self):
        """Posting a valid simulated call creates a CallLog."""
        CallLog.objects.create(
            applicant=self.applicant,
            consent_status=ConsentStatus.GIVEN,
            consent_recorded_at=timezone.now(),
            simulated_call=True,
        )
        response = self.client.post(
            reverse("calling:simulate_call", kwargs={"applicant_pk": self.applicant.pk}),
            {
                "call_outcome": CallOutcome.INTERESTED,
                "call_duration_seconds": 180,
                "operator_notes": "Candidate is interested in the role",
            },
        )
        self.assertEqual(response.status_code, 302)
        call = CallLog.objects.get(applicant=self.applicant, call_outcome=CallOutcome.INTERESTED)
        self.assertEqual(call.call_duration_seconds, 180)
        self.assertTrue(call.simulated_call)

    def test_call_log_list_view(self):
        response = self.client.get(reverse("calling:call_log_list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "calling/call_log_list.html")

    def test_applicant_call_logs_view(self):
        # Create a call log first
        CallLog.objects.create(
            applicant=self.applicant,
            consent_status=ConsentStatus.GIVEN,
            simulated_call=True,
        )
        response = self.client.get(
            reverse("calling:applicant_call_logs", kwargs={"applicant_pk": self.applicant.pk})
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "calling/applicant_call_logs.html")
        self.assertContains(response, "Calling Test")


class CallingFormTest(TestCase):
    """Tests for calling forms."""

    def test_simulate_call_form_valid(self):
        from .forms import SimulateCallForm
        form_data = {
            "call_outcome": CallOutcome.ANSWERED,
            "call_duration_seconds": 60,
            "operator_notes": "Good conversation",
        }
        form = SimulateCallForm(data=form_data)
        form.instance.consent_status = ConsentStatus.GIVEN
        self.assertTrue(form.is_valid())

    def test_simulate_call_form_missing_outcome(self):
        from .forms import SimulateCallForm
        form_data = {
            "call_duration_seconds": 60,
        }
        form = SimulateCallForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("call_outcome", form.errors)

    def test_consent_record_form_valid(self):
        from .forms import ConsentRecordForm
        form_data = {
            "consent_status": ConsentStatus.GIVEN,
            "consent_recorded_at": timezone.now(),
            "notes": "Verbal consent given",
        }
        form = ConsentRecordForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_opt_out_form_valid(self):
        from .forms import OptOutForm
        form_data = {
            "opt_out_at": timezone.now(),
            "notes": "Requested opt-out",
        }
        form = OptOutForm(data=form_data)
        self.assertTrue(form.is_valid())
