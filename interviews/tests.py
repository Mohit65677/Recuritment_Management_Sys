from django.test import TestCase
from django.core.exceptions import ValidationError
from .models import Interview, InterviewMode, InterviewStatus, ConfirmationStatus
from applicants.models import Applicant, Application, ApplicantCategory
from jobs.models import JobPosting
from accounts.models import Profile
from django.contrib.auth.models import User


class InterviewModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="interviewer", password="pass")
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
        self.application = Application.objects.create(
            applicant=self.applicant,
            job=self.job,
            application_status=Application.ApplicationStatus.APPLIED,
        )

    def test_interview_creation(self):
        interview = Interview.objects.create(
            application=self.application,
            interview_date="2025-01-15",
            interview_time="10:00:00",
            interview_mode=InterviewMode.VIRTUAL,
            venue_or_meeting_link="https://zoom.example.com/123",
            interviewer=self.profile,
            interview_status=InterviewStatus.SCHEDULED,
            confirmation_status=ConfirmationStatus.PENDING,
        )
        self.assertEqual(interview.application, self.application)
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
        self.assertEqual(InterviewStatus.COMPLETED, "COMPLETED")
        self.assertEqual(InterviewStatus.CANCELLED, "CANCELLED")
        self.assertEqual(InterviewStatus.NO_SHOW, "NO_SHOW")

    def test_confirmation_status_choices(self):
        self.assertEqual(ConfirmationStatus.PENDING, "PENDING")
        self.assertEqual(ConfirmationStatus.CONFIRMED, "CONFIRMED")
        self.assertEqual(ConfirmationStatus.DECLINED, "DECLINED")

    def test_interview_only_for_shortlisted(self):
        with self.assertRaises(ValidationError):
            interview = Interview(
                application=self.application,
                interview_date="2025-01-15",
                interview_time="10:00:00",
                interview_status=InterviewStatus.SCHEDULED,
            )
            interview.full_clean()

    def test_interview_str(self):
        interview = Interview.objects.create(
            application=self.application,
            interview_date="2025-01-15",
            interview_time="10:00:00",
        )
        self.assertIn("Sneha Reddy", str(interview))
