from django.test import TestCase, Client
from django.urls import reverse
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.contrib.auth.models import User

from accounts.models import Profile
from applicants.models import Applicant, Application, ApplicantCategory
from jobs.models import JobPosting
from .models import Interview, InterviewMode, InterviewStatus, ConfirmationStatus


class InterviewModelTest(TestCase):
    """Tests for Interview model fields, choices, and constraints."""

    def setUp(self):
        self.user = User.objects.create_user(username="interviewer", password="TestPass123!")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.job = JobPosting.objects.create(
            title="Senior Dev",
            description="Senior role",
            department="Engineering",
            location="Bangalore",
            created_by=self.profile,
        )
        self.applicant = Applicant.objects.create(
            full_name="Sneha Reddy",
            email="sneha@example.com",
            phone="+919876543213",
            applicant_category=ApplicantCategory.TECH,
        )
        self.shortlisted_app = Application.objects.create(
            applicant=self.applicant,
            job=self.job,
            application_status=Application.ApplicationStatus.APPLIED,
            shortlist_priority=5,
        )
        self.shortlisted_app.shortlisted_at = timezone.now()
        self.shortlisted_app.save()

    def test_interview_creation(self):
        interview = Interview.objects.create(
            application=self.shortlisted_app,
            interview_date="2025-01-15",
            interview_time="10:00:00",
            interview_mode=InterviewMode.VIRTUAL,
            venue_or_meeting_link="https://zoom.example.com/123",
            interviewer=self.profile,
            interview_status=InterviewStatus.SCHEDULED,
            confirmation_status=ConfirmationStatus.PENDING,
        )
        self.assertEqual(interview.application, self.shortlisted_app)
        self.assertEqual(interview.interview_mode, InterviewMode.VIRTUAL)
        self.assertEqual(interview.interview_status, InterviewStatus.SCHEDULED)
        self.assertEqual(interview.confirmation_status, ConfirmationStatus.PENDING)
        self.assertIsNotNone(interview.created_at)

    def test_interview_mode_choices(self):
        self.assertEqual(InterviewMode.IN_PERSON, "IN_PERSON")
        self.assertEqual(InterviewMode.VIRTUAL, "VIRTUAL")
        self.assertEqual(InterviewMode.PHONE, "PHONE")

    def test_interview_status_choices(self):
        self.assertEqual(InterviewStatus.SCHEDULED, "SCHEDULED")
        self.assertEqual(InterviewStatus.CONFIRMED, "CONFIRMED")
        self.assertEqual(InterviewStatus.RESCHEDULED, "RESCHEDULED")
        self.assertEqual(InterviewStatus.COMPLETED, "COMPLETED")
        self.assertEqual(InterviewStatus.CANCELLED, "CANCELLED")
        self.assertEqual(InterviewStatus.NO_SHOW, "NO_SHOW")
        self.assertEqual(InterviewStatus.NO_RESPONSE, "NO_RESPONSE")
        self.assertEqual(InterviewStatus.DECLINED, "DECLINED")

    def test_confirmation_status_choices(self):
        self.assertEqual(ConfirmationStatus.PENDING, "PENDING")
        self.assertEqual(ConfirmationStatus.CONFIRMED, "CONFIRMED")
        self.assertEqual(ConfirmationStatus.DECLINED, "DECLINED")
        self.assertEqual(ConfirmationStatus.NO_RESPONSE, "NO_RESPONSE")

    def test_interview_only_for_shortlisted(self):
        """Interview cannot be scheduled for non-shortlisted applications."""
        # Create a different job for the non-shortlisted application
        job2 = JobPosting.objects.create(
            title="Junior Dev",
            description="Junior role",
            department="Engineering",
            location="Bangalore",
            created_by=self.profile,
        )
        non_shortlisted = Application.objects.create(
            applicant=self.applicant,
            job=job2,
            application_status=Application.ApplicationStatus.APPLIED,
        )
        with self.assertRaises(ValidationError):
            interview = Interview(
                application=non_shortlisted,
                interview_date="2025-01-15",
                interview_time="10:00:00",
                interview_status=InterviewStatus.SCHEDULED,
            )
            interview.full_clean()

    def test_interview_str(self):
        interview = Interview.objects.create(
            application=self.shortlisted_app,
            interview_date="2025-01-15",
            interview_time="10:00:00",
        )
        self.assertIn("Sneha Reddy", str(interview))

    def test_reschedule_interview(self):
        """Test rescheduling creates a new interview linked to the old one."""
        interview = Interview.objects.create(
            application=self.shortlisted_app,
            interview_date="2025-01-15",
            interview_time="10:00:00",
            interview_mode=InterviewMode.VIRTUAL,
            interviewer=self.profile,
        )
        new_interview = interview.reschedule(
            new_date=timezone.now().date() + timezone.timedelta(days=7),
            new_time="14:00:00",
            new_mode=InterviewMode.IN_PERSON,
            new_venue="Conference Room A",
        )
        self.assertEqual(new_interview.rescheduled_from, interview)
        self.assertEqual(new_interview.reschedule_count, 1)
        self.assertEqual(interview.interview_status, InterviewStatus.RESCHEDULED)
        self.assertEqual(new_interview.interview_status, InterviewStatus.SCHEDULED)
        self.assertEqual(new_interview.interview_mode, InterviewMode.IN_PERSON)

    def test_cancel_interview(self):
        """Test cancelling an interview."""
        interview = Interview.objects.create(
            application=self.shortlisted_app,
            interview_date="2025-01-15",
            interview_time="10:00:00",
            interviewer=self.profile,
        )
        interview.cancel(reason="Candidate unavailable")
        self.assertEqual(interview.interview_status, InterviewStatus.CANCELLED)
        self.assertEqual(interview.cancellation_reason, "Candidate unavailable")
        self.assertIsNotNone(interview.cancelled_at)

    def test_confirm_interview(self):
        """Test confirming an interview."""
        interview = Interview.objects.create(
            application=self.shortlisted_app,
            interview_date="2025-01-15",
            interview_time="10:00:00",
            confirmation_status=ConfirmationStatus.PENDING,
        )
        interview.confirm()
        self.assertEqual(interview.confirmation_status, ConfirmationStatus.CONFIRMED)
        self.assertEqual(interview.interview_status, InterviewStatus.CONFIRMED)
        self.assertIsNotNone(interview.confirmed_at)

    def test_decline_interview(self):
        """Test declining an interview."""
        interview = Interview.objects.create(
            application=self.shortlisted_app,
            interview_date="2025-01-15",
            interview_time="10:00:00",
        )
        interview.decline()
        self.assertEqual(interview.confirmation_status, ConfirmationStatus.DECLINED)
        self.assertEqual(interview.interview_status, InterviewStatus.DECLINED)

    def test_mark_no_response(self):
        """Test marking interview as no response."""
        interview = Interview.objects.create(
            application=self.shortlisted_app,
            interview_date="2025-01-15",
            interview_time="10:00:00",
        )
        interview.mark_no_response()
        self.assertEqual(interview.confirmation_status, ConfirmationStatus.NO_RESPONSE)
        self.assertEqual(interview.interview_status, InterviewStatus.NO_RESPONSE)


class InterviewConflictTest(TestCase):
    """Tests for interviewer conflict detection."""

    def setUp(self):
        self.user1 = User.objects.create_user(username="interviewer1", password="TestPass123!")
        self.profile1 = Profile.objects.create(user=self.user1, role=Profile.Role.EMPLOYER)
        self.user2 = User.objects.create_user(username="interviewer2", password="TestPass123!")
        self.profile2 = Profile.objects.create(user=self.user2, role=Profile.Role.EMPLOYER)
        self.job = JobPosting.objects.create(
            title="Dev Role",
            description="Dev work",
            department="Engineering",
            location="Bangalore",
            created_by=self.profile1,
        )
        self.applicant1 = Applicant.objects.create(
            full_name="Candidate 1",
            email="c1@example.com",
            phone="+919876543214",
            applicant_category=ApplicantCategory.TECH,
        )
        self.applicant2 = Applicant.objects.create(
            full_name="Candidate 2",
            email="c2@example.com",
            phone="+919876543215",
            applicant_category=ApplicantCategory.TECH,
        )
        self.app1 = Application.objects.create(
            applicant=self.applicant1,
            job=self.job,
            application_status=Application.ApplicationStatus.APPLIED,
            shortlist_priority=5,
        )
        self.app1.shortlisted_at = timezone.now()
        self.app1.save()
        self.app2 = Application.objects.create(
            applicant=self.applicant2,
            job=self.job,
            application_status=Application.ApplicationStatus.APPLIED,
            shortlist_priority=5,
        )
        self.app2.shortlisted_at = timezone.now()
        self.app2.save()

    def test_interviewer_conflict_detected(self):
        """Same interviewer cannot have two interviews at the same time."""
        Interview.objects.create(
            application=self.app1,
            interview_date=timezone.now().date() + timezone.timedelta(days=1),
            interview_time="10:00:00",
            interviewer=self.profile1,
            interview_status=InterviewStatus.SCHEDULED,
        )
        with self.assertRaises(ValidationError):
            conflict = Interview(
                application=self.app2,
                interview_date=timezone.now().date() + timezone.timedelta(days=1),
                interview_time="10:00:00",
                interviewer=self.profile1,
                interview_status=InterviewStatus.SCHEDULED,
            )
            conflict.full_clean()

    def test_different_interviewer_no_conflict(self):
        """Different interviewers can have interviews at the same time."""
        Interview.objects.create(
            application=self.app1,
            interview_date=timezone.now().date() + timezone.timedelta(days=1),
            interview_time="10:00:00",
            interviewer=self.profile1,
            interview_status=InterviewStatus.SCHEDULED,
        )
        # Different interviewer at same time should be fine
        interview = Interview(
            application=self.app2,
            interview_date=timezone.now().date() + timezone.timedelta(days=1),
            interview_time="10:00:00",
            interviewer=self.profile2,
            interview_status=InterviewStatus.SCHEDULED,
        )
        interview.full_clean()  # Should not raise

    def test_cancelled_interview_no_conflict(self):
        """Cancelled interviews don't cause conflicts."""
        Interview.objects.create(
            application=self.app1,
            interview_date=timezone.now().date() + timezone.timedelta(days=1),
            interview_time="10:00:00",
            interviewer=self.profile1,
            interview_status=InterviewStatus.CANCELLED,
        )
        interview = Interview(
            application=self.app2,
            interview_date=timezone.now().date() + timezone.timedelta(days=1),
            interview_time="10:00:00",
            interviewer=self.profile1,
            interview_status=InterviewStatus.SCHEDULED,
        )
        interview.full_clean()  # Should not raise


class InterviewViewTest(TestCase):
    """Tests for interview views."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="recruiter", password="TestPass123!")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.client.login(username="recruiter", password="TestPass123!")

        self.job = JobPosting.objects.create(
            title="Dev Role",
            description="Dev work",
            department="Engineering",
            location="Bangalore",
            created_by=self.profile,
        )
        self.applicant = Applicant.objects.create(
            full_name="Interview Test",
            email="interview@example.com",
            phone="+919876543216",
        )
        self.application = Application.objects.create(
            applicant=self.applicant,
            job=self.job,
            application_status=Application.ApplicationStatus.APPLIED,
            shortlist_priority=5,
        )
        self.application.shortlisted_at = timezone.now()
        self.application.save()

    def test_interview_list_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("interviews:interview_list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_interview_list_view(self):
        response = self.client.get(reverse("interviews:interview_list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "interviews/interview_list.html")

    def test_interview_create_get(self):
        response = self.client.get(reverse("interviews:interview_create"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "interviews/interview_form.html")

    def test_interview_create_post_valid(self):
        response = self.client.post(
            reverse("interviews:interview_create"),
            {
                "application": self.application.pk,
                "interview_date": (timezone.now().date() + timezone.timedelta(days=7)).strftime("%Y-%m-%d"),
                "interview_time": "10:00:00",
                "interview_mode": InterviewMode.VIRTUAL,
                "venue_or_meeting_link": "https://zoom.example.com/123",
                "interviewer": self.profile.pk,
                "interview_status": InterviewStatus.SCHEDULED,
                "confirmation_status": ConfirmationStatus.PENDING,
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Interview.objects.filter(application=self.application).exists())

    def test_interview_detail_view(self):
        interview = Interview.objects.create(
            application=self.application,
            interview_date=timezone.now().date() + timezone.timedelta(days=7),
            interview_time="10:00:00",
            interviewer=self.profile,
        )
        response = self.client.get(reverse("interviews:interview_detail", kwargs={"pk": interview.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "interviews/interview_detail.html")
        self.assertContains(response, "Interview Test")

    def test_interview_update_post_valid(self):
        interview = Interview.objects.create(
            application=self.application,
            interview_date=timezone.now().date() + timezone.timedelta(days=7),
            interview_time="10:00:00",
            interviewer=self.profile,
        )
        response = self.client.post(
            reverse("interviews:interview_update", kwargs={"pk": interview.pk}),
            {
                "application": self.application.pk,
                "interview_date": (timezone.now().date() + timezone.timedelta(days=14)).strftime("%Y-%m-%d"),
                "interview_time": "14:00:00",
                "interview_mode": InterviewMode.IN_PERSON,
                "venue_or_meeting_link": "Conference Room A",
                "interviewer": self.profile.pk,
                "interview_status": InterviewStatus.SCHEDULED,
                "confirmation_status": ConfirmationStatus.PENDING,
            },
        )
        self.assertEqual(response.status_code, 302)
        interview.refresh_from_db()
        self.assertEqual(interview.interview_time.strftime("%H:%M"), "14:00")

    def test_interview_cancel_post(self):
        interview = Interview.objects.create(
            application=self.application,
            interview_date=timezone.now().date() + timezone.timedelta(days=7),
            interview_time="10:00:00",
            interviewer=self.profile,
        )
        response = self.client.post(
            reverse("interviews:interview_cancel", kwargs={"pk": interview.pk}),
            {"reason": "Candidate unavailable"},
        )
        self.assertEqual(response.status_code, 302)
        interview.refresh_from_db()
        self.assertEqual(interview.interview_status, InterviewStatus.CANCELLED)

    def test_interview_confirm_post(self):
        interview = Interview.objects.create(
            application=self.application,
            interview_date=timezone.now().date() + timezone.timedelta(days=7),
            interview_time="10:00:00",
            confirmation_status=ConfirmationStatus.PENDING,
        )
        response = self.client.post(
            reverse("interviews:interview_confirm", kwargs={"pk": interview.pk}),
            {"action": "confirm"},
        )
        self.assertEqual(response.status_code, 302)
        interview.refresh_from_db()
        self.assertEqual(interview.confirmation_status, ConfirmationStatus.CONFIRMED)

    def test_interview_decline_post(self):
        interview = Interview.objects.create(
            application=self.application,
            interview_date=timezone.now().date() + timezone.timedelta(days=7),
            interview_time="10:00:00",
            confirmation_status=ConfirmationStatus.PENDING,
        )
        response = self.client.post(
            reverse("interviews:interview_confirm", kwargs={"pk": interview.pk}),
            {"action": "decline"},
        )
        self.assertEqual(response.status_code, 302)
        interview.refresh_from_db()
        self.assertEqual(interview.confirmation_status, ConfirmationStatus.DECLINED)

    def test_hiring_team_schedule_view(self):
        response = self.client.get(reverse("interviews:hiring_team_schedule"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "interviews/hiring_team_schedule.html")

    def test_interview_history_view(self):
        Interview.objects.create(
            application=self.application,
            interview_date=timezone.now().date() + timezone.timedelta(days=7),
            interview_time="10:00:00",
            interviewer=self.profile,
        )
        response = self.client.get(
            reverse("interviews:interview_history", kwargs={"applicant_pk": self.applicant.pk})
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "interviews/interview_history.html")
        self.assertContains(response, "Interview Test")


class InterviewFormTest(TestCase):
    """Tests for InterviewForm validation."""

    def setUp(self):
        self.user = User.objects.create_user(username="emp", password="TestPass123!")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.job = JobPosting.objects.create(
            title="Dev Role",
            description="Dev work",
            department="Engineering",
            location="Bangalore",
            created_by=self.profile,
        )
        self.applicant = Applicant.objects.create(
            full_name="Test Candidate",
            email="test@example.com",
            phone="+919876543217",
        )
        self.application = Application.objects.create(
            applicant=self.applicant,
            job=self.job,
            application_status=Application.ApplicationStatus.APPLIED,
            shortlist_priority=5,
        )
        self.application.shortlisted_at = timezone.now()
        self.application.save()

    def test_valid_form(self):
        form_data = {
            "application": self.application.pk,
            "interview_date": (timezone.now().date() + timezone.timedelta(days=7)).strftime("%Y-%m-%d"),
            "interview_time": "10:00:00",
            "interview_mode": InterviewMode.VIRTUAL,
            "venue_or_meeting_link": "https://zoom.example.com/123",
            "interviewer": self.profile.pk,
            "interview_status": InterviewStatus.SCHEDULED,
            "confirmation_status": ConfirmationStatus.PENDING,
        }
        form = None
        from .forms import InterviewForm
        form = InterviewForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_form_past_date_rejected(self):
        from .forms import InterviewForm
        form_data = {
            "application": self.application.pk,
            "interview_date": (timezone.now().date() - timezone.timedelta(days=1)).strftime("%Y-%m-%d"),
            "interview_time": "10:00:00",
            "interview_mode": InterviewMode.VIRTUAL,
            "interviewer": self.profile.pk,
        }
        form = InterviewForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("interview_date", form.errors)

    def test_form_conflict_detected(self):
        from .forms import InterviewForm
        # Create existing interview
        Interview.objects.create(
            application=self.application,
            interview_date=timezone.now().date() + timezone.timedelta(days=7),
            interview_time="10:00:00",
            interviewer=self.profile,
            interview_status=InterviewStatus.SCHEDULED,
        )
        # Create another application with a different job for conflict test
        job2 = JobPosting.objects.create(
            title="Dev Role 2",
            description="Dev work 2",
            department="Engineering",
            location="Bangalore",
            created_by=self.profile,
        )
        app2 = Application.objects.create(
            applicant=self.applicant,
            job=job2,
            application_status=Application.ApplicationStatus.APPLIED,
            shortlist_priority=5,
        )
        app2.shortlisted_at = timezone.now()
        app2.save()

        form_data = {
            "application": app2.pk,
            "interview_date": (timezone.now().date() + timezone.timedelta(days=7)).strftime("%Y-%m-%d"),
            "interview_time": "10:00:00",
            "interview_mode": InterviewMode.VIRTUAL,
            "interviewer": self.profile.pk,
        }
        form = InterviewForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("__all__", form.errors)
