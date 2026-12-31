from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth.models import User
from datetime import timedelta

from accounts.models import Profile
from applicants.models import Applicant, Application, ApplicantCategory
from jobs.models import JobPosting
from calling.models import CallLog, CallOutcome, ConsentStatus
from interviews.models import Interview, InterviewStatus, ConfirmationStatus, InterviewMode


class ReportsDashboardTest(TestCase):
    """Tests for the main reports dashboard."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="recruiter", password="TestPass123!")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.client.login(username="recruiter", password="TestPass123!")

        # Create test data
        self.job1 = JobPosting.objects.create(
            title="Python Developer",
            description="Backend role",
            department="Engineering",
            location="Bangalore",
            employment_type=JobPosting.EmploymentType.FULL_TIME,
            required_skills="Python, Django",
            experience_required=3,
            source=JobPosting.Source.INDEED,
            external_reference="INDEED-001",
            posting_status=JobPosting.PostingStatus.ACTIVE,
            created_by=self.profile,
        )
        self.job2 = JobPosting.objects.create(
            title="Frontend Developer",
            description="Frontend role",
            department="Engineering",
            location="Remote",
            employment_type=JobPosting.EmploymentType.PART_TIME,
            required_skills="React, TypeScript",
            experience_required=2,
            source=JobPosting.Source.PORTAL,
            external_reference="PORTAL-001",
            posting_status=JobPosting.PostingStatus.DRAFT,
            created_by=self.profile,
        )

        self.applicant1 = Applicant.objects.create(
            full_name="Ravi Kumar",
            email="ravi@example.com",
            phone="+919876543210",
            location="Bangalore",
            education="B.Tech",
            skills="Python, Django",
            experience_years=3,
            applicant_category=ApplicantCategory.TECH,
        )
        self.applicant2 = Applicant.objects.create(
            full_name="Priya Sharma",
            email="priya@example.com",
            phone="+919876543211",
            location="Delhi",
            education="M.Tech",
            skills="Java, Spring",
            experience_years=5,
            applicant_category=ApplicantCategory.SALES,
        )

        self.app1 = Application.objects.create(
            applicant=self.applicant1,
            job=self.job1,
            application_status=Application.ApplicationStatus.APPLIED,
            screening_status=Application.ScreeningStatus.PENDING,
            shortlist_priority=5,
        )
        self.app1.shortlisted_at = timezone.now()
        self.app1.save()

        self.app2 = Application.objects.create(
            applicant=self.applicant2,
            job=self.job2,
            application_status=Application.ApplicationStatus.ON_HOLD,
            screening_status=Application.ScreeningStatus.PASSED,
            shortlist_priority=0,
        )

        self.call1 = CallLog.objects.create(
            applicant=self.applicant1,
            consent_status=ConsentStatus.GIVEN,
            consent_recorded_at=timezone.now(),
            call_outcome=CallOutcome.INTERESTED,
            call_duration_seconds=120,
            simulated_call=True,
        )

        self.interview1 = Interview.objects.create(
            application=self.app1,
            interview_date=timezone.now().date() + timedelta(days=7),
            interview_time="10:00:00",
            interview_mode=InterviewMode.VIRTUAL,
            interviewer=self.profile,
            interview_status=InterviewStatus.SCHEDULED,
            confirmation_status=ConfirmationStatus.PENDING,
            rating=4,
        )

    def test_dashboard_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("reports:dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_dashboard_view(self):
        response = self.client.get(reverse("reports:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "reports/reports_dashboard.html")
        self.assertContains(response, "Total Jobs")
        self.assertContains(response, "Total Applicants")

    def test_dashboard_total_jobs(self):
        response = self.client.get(reverse("reports:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_jobs"], 2)

    def test_dashboard_active_jobs(self):
        response = self.client.get(reverse("reports:dashboard"))
        self.assertEqual(response.context["active_jobs"], 1)

    def test_dashboard_total_applicants(self):
        response = self.client.get(reverse("reports:dashboard"))
        self.assertEqual(response.context["total_applicants"], 2)

    def test_dashboard_category_data(self):
        response = self.client.get(reverse("reports:dashboard"))
        self.assertEqual(len(response.context["category_labels"]), 2)

    def test_dashboard_shortlisted_count(self):
        response = self.client.get(reverse("reports:dashboard"))
        self.assertEqual(response.context["shortlisted_count"], 1)

    def test_dashboard_on_hold_count(self):
        response = self.client.get(reverse("reports:dashboard"))
        self.assertEqual(response.context["on_hold_candidates"], 1)

    def test_dashboard_not_shortlisted_count(self):
        response = self.client.get(reverse("reports:dashboard"))
        self.assertEqual(response.context["not_shortlisted_candidates"], 0)

    def test_dashboard_total_calls(self):
        response = self.client.get(reverse("reports:dashboard"))
        self.assertEqual(response.context["total_calls"], 1)

    def test_dashboard_total_interviews(self):
        response = self.client.get(reverse("reports:dashboard"))
        self.assertEqual(response.context["total_interviews"], 1)


class ReportJobsTest(TestCase):
    """Tests for the jobs report view."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="recruiter2", password="TestPass123!")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.client.login(username="recruiter2", password="TestPass123!")

        self.job1 = JobPosting.objects.create(
            title="Python Developer",
            description="Backend role",
            department="Engineering",
            location="Bangalore",
            posting_status=JobPosting.PostingStatus.ACTIVE,
            created_by=self.profile,
        )
        self.job2 = JobPosting.objects.create(
            title="Frontend Developer",
            description="Frontend role",
            department="Engineering",
            location="Remote",
            posting_status=JobPosting.PostingStatus.DRAFT,
            created_by=self.profile,
        )

    def test_jobs_report_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("reports:report_jobs"))
        self.assertEqual(response.status_code, 302)

    def test_jobs_report_view(self):
        response = self.client.get(reverse("reports:report_jobs"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "reports/report_jobs.html")
        self.assertEqual(response.context["total"], 2)
        self.assertEqual(response.context["active"], 1)
        self.assertEqual(response.context["closed"], 0)

    def test_jobs_report_filter_by_status(self):
        response = self.client.get(reverse("reports:report_jobs") + "?status=DRAFT")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["jobs"]), 1)
        self.assertContains(response, "Frontend Developer")


class ReportApplicantsTest(TestCase):
    """Tests for the applicants report view."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="recruiter3", password="TestPass123!")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.client.login(username="recruiter3", password="TestPass123!")

        self.applicant1 = Applicant.objects.create(
            full_name="Ravi Kumar",
            email="ravi@example.com",
            phone="+919876543210",
            location="Bangalore",
            skills="Python, Django",
            experience_years=3,
            applicant_category=ApplicantCategory.TECH,
        )
        self.applicant2 = Applicant.objects.create(
            full_name="Priya Sharma",
            email="priya@example.com",
            phone="+919876543211",
            location="Delhi",
            skills="Java, Spring",
            experience_years=5,
            applicant_category=ApplicantCategory.SALES,
        )

    def test_applicants_report_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("reports:report_applicants"))
        self.assertEqual(response.status_code, 302)

    def test_applicants_report_view(self):
        response = self.client.get(reverse("reports:report_applicants"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "reports/report_applicants.html")
        self.assertEqual(response.context["total"], 2)

    def test_applicants_report_filter_by_category(self):
        response = self.client.get(reverse("reports:report_applicants") + "?category=TECH")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["applicants"]), 1)
        self.assertContains(response, "Ravi Kumar")

    def test_applicants_report_filter_by_search(self):
        response = self.client.get(reverse("reports:report_applicants") + "?search=Priya")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["applicants"]), 1)
        self.assertContains(response, "Priya Sharma")


class ReportApplicationsTest(TestCase):
    """Tests for the applications report view."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="recruiter4", password="TestPass123!")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.client.login(username="recruiter4", password="TestPass123!")

        self.job = JobPosting.objects.create(
            title="Dev Role",
            description="Dev work",
            department="Engineering",
            location="Bangalore",
            posting_status=JobPosting.PostingStatus.ACTIVE,
            created_by=self.profile,
        )
        self.applicant = Applicant.objects.create(
            full_name="Test Candidate",
            email="test@example.com",
            phone="+919876543212",
        )
        self.applicant2 = Applicant.objects.create(
            full_name="Test Candidate 2",
            email="test2@example.com",
            phone="+919876543213",
        )
        self.app1 = Application.objects.create(
            applicant=self.applicant,
            job=self.job,
            application_status=Application.ApplicationStatus.APPLIED,
            screening_status=Application.ScreeningStatus.PENDING,
            shortlist_priority=5,
        )
        self.app2 = Application.objects.create(
            applicant=self.applicant2,
            job=self.job,
            application_status=Application.ApplicationStatus.REVIEWING,
            screening_status=Application.ScreeningStatus.PASSED,
            shortlist_priority=0,
        )

    def test_applications_report_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("reports:report_applications"))
        self.assertEqual(response.status_code, 302)

    def test_applications_report_view(self):
        response = self.client.get(reverse("reports:report_applications"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "reports/report_applications.html")
        self.assertEqual(response.context["total"], 2)
        self.assertEqual(response.context["applied"], 1)
        self.assertEqual(response.context["reviewing"], 1)
        self.assertEqual(response.context["shortlisted"], 1)

    def test_applications_report_filter_by_status(self):
        response = self.client.get(reverse("reports:report_applications") + "?status=REVIEWING")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["applications"]), 1)


class ReportCallingTest(TestCase):
    """Tests for the calling report view."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="recruiter5", password="TestPass123!")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.client.login(username="recruiter5", password="TestPass123!")

        self.applicant = Applicant.objects.create(
            full_name="Call Test",
            email="call@example.com",
            phone="+919876543213",
        )

        self.call1 = CallLog.objects.create(
            applicant=self.applicant,
            consent_status=ConsentStatus.GIVEN,
            consent_recorded_at=timezone.now(),
            call_outcome=CallOutcome.INTERESTED,
            call_duration_seconds=120,
            simulated_call=True,
        )
        self.call2 = CallLog.objects.create(
            applicant=self.applicant,
            consent_status=ConsentStatus.NOT_GIVEN,
            call_outcome=CallOutcome.NO_ANSWER,
            simulated_call=True,
        )

    def test_calling_report_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("reports:report_calling"))
        self.assertEqual(response.status_code, 302)

    def test_calling_report_view(self):
        response = self.client.get(reverse("reports:report_calling"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "reports/report_calling.html")
        self.assertEqual(response.context["total"], 2)

    def test_calling_report_filter_by_outcome(self):
        response = self.client.get(reverse("reports:report_calling") + "?outcome=NO_ANSWER")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["calls"]), 1)


class ReportInterviewsTest(TestCase):
    """Tests for the interviews report view."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="recruiter6", password="TestPass123!")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.client.login(username="recruiter6", password="TestPass123!")

        self.job = JobPosting.objects.create(
            title="Dev Role",
            description="Dev work",
            department="Engineering",
            location="Bangalore",
            posting_status=JobPosting.PostingStatus.ACTIVE,
            created_by=self.profile,
        )
        self.applicant = Applicant.objects.create(
            full_name="Interview Candidate",
            email="interview@example.com",
            phone="+919876543214",
        )
        self.app = Application.objects.create(
            applicant=self.applicant,
            job=self.job,
            application_status=Application.ApplicationStatus.APPLIED,
            shortlist_priority=5,
        )
        self.app.shortlisted_at = timezone.now()
        self.app.save()

        self.interview1 = Interview.objects.create(
            application=self.app,
            interview_date=timezone.now().date() + timedelta(days=7),
            interview_time="10:00:00",
            interview_mode=InterviewMode.VIRTUAL,
            interviewer=self.profile,
            interview_status=InterviewStatus.SCHEDULED,
            confirmation_status=ConfirmationStatus.PENDING,
            rating=4,
        )

    def test_interviews_report_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("reports:report_interviews"))
        self.assertEqual(response.status_code, 302)

    def test_interviews_report_view(self):
        response = self.client.get(reverse("reports:report_interviews"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "reports/report_interviews.html")
        self.assertEqual(response.context["total"], 1)
        self.assertEqual(response.context["scheduled"], 1)


class RecruitmentSummaryTest(TestCase):
    """Tests for the recruitment summary view."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="recruiter7", password="TestPass123!")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.client.login(username="recruiter7", password="TestPass123!")

        self.job = JobPosting.objects.create(
            title="Dev Role",
            description="Dev work",
            department="Engineering",
            location="Bangalore",
            posting_status=JobPosting.PostingStatus.ACTIVE,
            created_by=self.profile,
        )
        self.applicant = Applicant.objects.create(
            full_name="Summary Candidate",
            email="summary@example.com",
            phone="+919876543215",
        )
        self.app = Application.objects.create(
            applicant=self.applicant,
            job=self.job,
            application_status=Application.ApplicationStatus.APPLIED,
            shortlist_priority=5,
        )
        self.app.shortlisted_at = timezone.now()
        self.app.save()

        self.call = CallLog.objects.create(
            applicant=self.applicant,
            consent_status=ConsentStatus.GIVEN,
            consent_recorded_at=timezone.now(),
            call_outcome=CallOutcome.INTERESTED,
            simulated_call=True,
        )

        self.interview = Interview.objects.create(
            application=self.app,
            interview_date=timezone.now().date() + timedelta(days=7),
            interview_time="10:00:00",
            interviewer=self.profile,
            interview_status=InterviewStatus.SCHEDULED,
        )

    def test_recruitment_summary_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("reports:recruitment_summary"))
        self.assertEqual(response.status_code, 302)

    def test_recruitment_summary_view(self):
        response = self.client.get(reverse("reports:recruitment_summary"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "reports/recruitment_summary.html")
        self.assertEqual(response.context["total_jobs"], 1)
        self.assertEqual(response.context["total_applicants"], 1)
        self.assertEqual(response.context["total_applications"], 1)
        self.assertEqual(response.context["total_interviews"], 1)
        self.assertEqual(response.context["total_calls"], 1)


class CSVExportTest(TestCase):
    """Tests for CSV export views."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="recruiter8", password="TestPass123!")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.client.login(username="recruiter8", password="TestPass123!")

        self.job = JobPosting.objects.create(
            title="Dev Role",
            description="Dev work",
            department="Engineering",
            location="Bangalore",
            posting_status=JobPosting.PostingStatus.ACTIVE,
            created_by=self.profile,
        )
        self.applicant = Applicant.objects.create(
            full_name="Export Candidate",
            email="export@example.com",
            phone="+919876543216",
            location="Bangalore",
            skills="Python, Django",
            experience_years=3,
            applicant_category=ApplicantCategory.TECH,
        )
        self.app = Application.objects.create(
            applicant=self.applicant,
            job=self.job,
            application_status=Application.ApplicationStatus.APPLIED,
            shortlist_priority=5,
        )
        self.app.shortlisted_at = timezone.now()
        self.app.save()

        self.call = CallLog.objects.create(
            applicant=self.applicant,
            consent_status=ConsentStatus.GIVEN,
            consent_recorded_at=timezone.now(),
            call_outcome=CallOutcome.INTERESTED,
            call_duration_seconds=120,
            simulated_call=True,
        )

        self.interview = Interview.objects.create(
            application=self.app,
            interview_date=timezone.now().date() + timedelta(days=7),
            interview_time="10:00:00",
            interviewer=self.profile,
            interview_status=InterviewStatus.SCHEDULED,
        )

    def test_export_applicants_csv(self):
        response = self.client.get(reverse("reports:export_applicants"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")
        self.assertIn("attachment; filename=", response["Content-Disposition"])
        content = response.content.decode("utf-8")
        self.assertIn("Export Candidate", content)
        self.assertIn("export@example.com", content)
        self.assertIn("Full Name", content)

    def test_export_applicants_csv_with_filter(self):
        response = self.client.get(reverse("reports:export_applicants") + "?category=TECH")
        self.assertEqual(response.status_code, 200)
        content = response.content.decode("utf-8")
        self.assertIn("Export Candidate", content)

    def test_export_interviews_csv(self):
        response = self.client.get(reverse("reports:export_interviews"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")
        self.assertIn("attachment; filename=", response["Content-Disposition"])
        content = response.content.decode("utf-8")
        self.assertIn("Export Candidate", content)
        self.assertIn("Dev Role", content)
        self.assertIn("Candidate", content)

    def test_export_calling_csv(self):
        response = self.client.get(reverse("reports:export_calling"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv")
        self.assertIn("attachment; filename=", response["Content-Disposition"])
        content = response.content.decode("utf-8")
        self.assertIn("Export Candidate", content)
        self.assertIn("+919876543216", content)

    def test_export_csv_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("reports:export_applicants"))
        self.assertEqual(response.status_code, 302)
        response = self.client.get(reverse("reports:export_interviews"))
        self.assertEqual(response.status_code, 302)
        response = self.client.get(reverse("reports:export_calling"))
        self.assertEqual(response.status_code, 302)
