from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.management import call_command

from accounts.models import Profile
from .models import JobPosting
from .forms import JobPostingForm


class JobPostingModelTest(TestCase):
    """Tests for JobPosting model fields, choices, and constraints."""

    def setUp(self):
        self.user = User.objects.create_user(username="employer1", password="testpass123")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)

    def test_job_posting_creation(self):
        job = JobPosting.objects.create(
            title="Python Developer",
            description="Develop backend services",
            department="Engineering",
            location="Bangalore",
            employment_type=JobPosting.EmploymentType.FULL_TIME,
            required_skills="Python, Django",
            experience_required=3,
            salary_range="10-15 LPA",
            source=JobPosting.Source.INDEED,
            external_reference="INDEED-001",
            posting_url="https://indeed.com/job/123",
            posting_status=JobPosting.PostingStatus.ACTIVE,
            created_by=self.profile,
        )
        self.assertEqual(job.title, "Python Developer")
        self.assertEqual(job.department, "Engineering")
        self.assertEqual(job.posting_status, JobPosting.PostingStatus.ACTIVE)
        self.assertIsNotNone(job.posting_date)
        self.assertIsNotNone(job.created_at)

    def test_employment_type_choices(self):
        self.assertEqual(JobPosting.EmploymentType.FULL_TIME, "FULL_TIME")
        self.assertEqual(JobPosting.EmploymentType.PART_TIME, "PART_TIME")
        self.assertEqual(JobPosting.EmploymentType.CONTRACT, "CONTRACT")
        self.assertEqual(JobPosting.EmploymentType.INTERNSHIP, "INTERNSHIP")

    def test_source_choices(self):
        self.assertEqual(JobPosting.Source.INDEED, "INDEED")
        self.assertEqual(JobPosting.Source.PORTAL, "PORTAL")
        self.assertEqual(JobPosting.Source.REFERRAL, "REFERRAL")
        self.assertEqual(JobPosting.Source.DIRECT, "DIRECT")

    def test_posting_status_choices(self):
        self.assertEqual(JobPosting.PostingStatus.DRAFT, "DRAFT")
        self.assertEqual(JobPosting.PostingStatus.ACTIVE, "ACTIVE")
        self.assertEqual(JobPosting.PostingStatus.CLOSED, "CLOSED")
        self.assertEqual(JobPosting.PostingStatus.ARCHIVED, "ARCHIVED")

    def test_experience_validation(self):
        job = JobPosting(
            title="Invalid Job",
            description="Test",
            department="IT",
            location="Remote",
            experience_required=50,  # exceeds MaxValueValidator(30)
            created_by=self.profile,
        )
        with self.assertRaises(ValidationError):
            job.full_clean()

    def test_job_str(self):
        job = JobPosting.objects.create(
            title="Data Analyst",
            description="Analyze data",
            department="Analytics",
            location="Delhi",
            created_by=self.profile,
        )
        self.assertIn("Data Analyst", str(job))


class JobPostingFormTest(TestCase):
    """Tests for JobPostingForm validation."""

    def setUp(self):
        self.user = User.objects.create_user(username="employer1", password="testpass123")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)

    def test_valid_form(self):
        form_data = {
            "title": "Python Developer",
            "description": "Backend development role",
            "department": "Engineering",
            "location": "Bangalore",
            "employment_type": JobPosting.EmploymentType.FULL_TIME,
            "required_skills": "Python, Django",
            "experience_required": 3,
            "salary_range": "10-15 LPA",
            "source": JobPosting.Source.INDEED,
            "external_reference": "INDEED-001",
            "posting_url": "https://indeed.com/job/123",
            "posting_status": JobPosting.PostingStatus.ACTIVE,
        }
        form = JobPostingForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_form_missing_title(self):
        form_data = {
            "title": "",
            "description": "Test",
            "department": "IT",
            "location": "Remote",
            "created_by": self.profile,
        }
        form = JobPostingForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("title", form.errors)

    def test_form_experience_out_of_range(self):
        form_data = {
            "title": "Test Job",
            "description": "Test",
            "department": "IT",
            "location": "Remote",
            "employment_type": JobPosting.EmploymentType.FULL_TIME,
            "experience_required": 50,  # exceeds MaxValueValidator(30)
        }
        form = JobPostingForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("experience_required", form.errors)


class JobPostingCRUDTest(TestCase):
    """Tests for Create, Read, Update, Delete views."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="recruiter", password="TestPass123!")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.client.login(username="recruiter", password="TestPass123!")

        self.job = JobPosting.objects.create(
            title="Senior Developer",
            description="Senior role",
            department="Engineering",
            location="Bangalore",
            employment_type=JobPosting.EmploymentType.FULL_TIME,
            required_skills="Python, Django",
            experience_required=5,
            salary_range="15-20 LPA",
            source=JobPosting.Source.INDEED,
            external_reference="INDEED-SENIOR-001",
            posting_status=JobPosting.PostingStatus.ACTIVE,
            created_by=self.profile,
        )

    def test_job_list_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("jobs:job_list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_job_list_view(self):
        response = self.client.get(reverse("jobs:job_list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "jobs/job_list.html")
        self.assertContains(response, "Senior Developer")

    def test_job_detail_view(self):
        response = self.client.get(reverse("jobs:job_detail", kwargs={"pk": self.job.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "jobs/job_detail.html")
        self.assertContains(response, "Senior Developer")
        self.assertContains(response, "Engineering")

    def test_job_detail_404(self):
        response = self.client.get(reverse("jobs:job_detail", kwargs={"pk": 99999}))
        self.assertEqual(response.status_code, 404)

    def test_job_create_get(self):
        response = self.client.get(reverse("jobs:job_create"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "jobs/job_form.html")

    def test_job_create_post_valid(self):
        response = self.client.post(
            reverse("jobs:job_create"),
            {
                "title": "Data Analyst",
                "description": "Analyze data",
                "department": "Analytics",
                "location": "Delhi",
                "employment_type": JobPosting.EmploymentType.FULL_TIME,
                "required_skills": "SQL, Python",
                "experience_required": 3,
                "salary_range": "8-12 LPA",
                "source": JobPosting.Source.PORTAL,
                "external_reference": "PORTAL-ANALYST-001",
                "posting_url": "https://indeed.com/job/456",
                "posting_status": JobPosting.PostingStatus.DRAFT,
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(JobPosting.objects.filter(title="Data Analyst").exists())

    def test_job_create_post_invalid(self):
        response = self.client.post(
            reverse("jobs:job_create"),
            {
                "title": "",  # missing required title
                "description": "Test",
                "department": "IT",
                "location": "Remote",
            },
        )
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertFalse(form.is_valid())
        self.assertIn("title", form.errors)
        self.assertEqual(form.errors["title"], ["This field is required."])

    def test_job_update_get(self):
        response = self.client.get(reverse("jobs:job_update", kwargs={"pk": self.job.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "jobs/job_form.html")

    def test_job_update_post_valid(self):
        response = self.client.post(
            reverse("jobs:job_update", kwargs={"pk": self.job.pk}),
            {
                "title": "Senior Python Developer",
                "description": "Updated senior role",
                "department": "Engineering",
                "location": "Bangalore",
                "employment_type": JobPosting.EmploymentType.FULL_TIME,
                "required_skills": "Python, Django, DRF",
                "experience_required": 6,
                "salary_range": "18-25 LPA",
                "source": JobPosting.Source.INDEED,
                "external_reference": "INDEED-SENIOR-001",
                "posting_url": "https://indeed.com/job/789",
                "posting_status": JobPosting.PostingStatus.ACTIVE,
            },
        )
        self.assertEqual(response.status_code, 302)
        self.job.refresh_from_db()
        self.assertEqual(self.job.title, "Senior Python Developer")
        self.assertEqual(self.job.experience_required, 6)

    def test_job_update_post_invalid(self):
        response = self.client.post(
            reverse("jobs:job_update", kwargs={"pk": self.job.pk}),
            {
                "title": "",  # missing required title
                "description": "Test",
                "department": "IT",
                "location": "Remote",
                "employment_type": JobPosting.EmploymentType.FULL_TIME,
                "experience_required": 5,
                "source": JobPosting.Source.INDEED,
                "external_reference": "INDEED-SENIOR-001",
                "posting_status": JobPosting.PostingStatus.DRAFT,
            },
        )
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertFalse(form.is_valid())
        self.assertIn("title", form.errors)
        self.assertEqual(form.errors["title"], ["This field is required."])

    def test_job_delete_get(self):
        response = self.client.get(reverse("jobs:job_delete", kwargs={"pk": self.job.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "jobs/job_delete_confirm.html")

    def test_job_delete_post(self):
        response = self.client.post(reverse("jobs:job_delete", kwargs={"pk": self.job.pk}))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(JobPosting.objects.filter(pk=self.job.pk).exists())


class JobPostingFilterTest(TestCase):
    """Tests for search and filtering on the job list view."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="recruiter", password="TestPass123!")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.client.login(username="recruiter", password="TestPass123!")

        JobPosting.objects.create(
            title="Python Developer",
            description="Backend role",
            department="Engineering",
            location="Bangalore",
            employment_type=JobPosting.EmploymentType.FULL_TIME,
            required_skills="Python, Django",
            experience_required=3,
            source=JobPosting.Source.INDEED,
            external_reference="INDEED-PY-001",
            posting_status=JobPosting.PostingStatus.ACTIVE,
            created_by=self.profile,
        )
        JobPosting.objects.create(
            title="Frontend Developer",
            description="Frontend role",
            department="Engineering",
            location="Remote",
            employment_type=JobPosting.EmploymentType.PART_TIME,
            required_skills="React, TypeScript",
            experience_required=2,
            source=JobPosting.Source.PORTAL,
            external_reference="PORTAL-FE-001",
            posting_status=JobPosting.PostingStatus.DRAFT,
            created_by=self.profile,
        )
        JobPosting.objects.create(
            title="Data Analyst",
            description="Data role",
            department="Analytics",
            location="Hyderabad",
            employment_type=JobPosting.EmploymentType.CONTRACT,
            required_skills="SQL, Python",
            experience_required=4,
            source=JobPosting.Source.INDEED,
            external_reference="INDEED-DA-001",
            posting_status=JobPosting.PostingStatus.CLOSED,
            created_by=self.profile,
        )

    def test_job_list_search_by_title(self):
        response = self.client.get(reverse("jobs:job_list") + "?search=Python")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Python Developer")
        self.assertContains(response, "Data Analyst")
        self.assertNotContains(response, "Frontend Developer")

    def test_job_list_search_by_department(self):
        response = self.client.get(reverse("jobs:job_list") + "?search=Analytics")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Data Analyst")
        self.assertNotContains(response, "Python Developer")

    def test_job_list_search_by_location(self):
        response = self.client.get(reverse("jobs:job_list") + "?search=Bangalore")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Python Developer")
        self.assertNotContains(response, "Data Analyst")

    def test_job_list_filter_by_status(self):
        response = self.client.get(reverse("jobs:job_list") + "?status=ACTIVE")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Python Developer")
        self.assertNotContains(response, "Frontend Developer")
        self.assertNotContains(response, "Data Analyst")

    def test_job_list_filter_by_status_draft(self):
        response = self.client.get(reverse("jobs:job_list") + "?status=DRAFT")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Frontend Developer")
        self.assertNotContains(response, "Python Developer")

    def test_job_list_filter_by_employment_type(self):
        response = self.client.get(reverse("jobs:job_list") + "?employment_type=CONTRACT")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Data Analyst")
        self.assertNotContains(response, "Python Developer")

    def test_job_list_combined_search_and_filter(self):
        response = self.client.get(
            reverse("jobs:job_list") + "?search=Developer&status=ACTIVE"
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Python Developer")
        self.assertNotContains(response, "Frontend Developer")  # DRAFT, not ACTIVE

    def test_job_list_clear_filters(self):
        response = self.client.get(reverse("jobs:job_list") + "?search=Python")
        self.assertContains(response, "Python Developer")
        response = self.client.get(reverse("jobs:job_list"))
        self.assertContains(response, "Python Developer")
        self.assertContains(response, "Frontend Developer")
        self.assertContains(response, "Data Analyst")


class DemoDataCommandTest(TestCase):
    """Tests for the demo_data management command."""

    def test_demo_data_creates_three_jobs(self):
        # Create a user profile first so the command can link created_by
        user = User.objects.create_user(username="demo_recruiter", password="DemoPass123!")
        Profile.objects.create(user=user, role=Profile.Role.EMPLOYER)

        call_command("demo_data")
        self.assertEqual(JobPosting.objects.count(), 3)
        self.assertTrue(JobPosting.objects.filter(external_reference="INDEED-2024-001").exists())
        self.assertTrue(JobPosting.objects.filter(external_reference="PORTAL-2024-045").exists())
        self.assertTrue(JobPosting.objects.filter(external_reference="INDEED-2024-012").exists())

    def test_demo_data_does_not_duplicate_on_re_run(self):
        user = User.objects.create_user(username="demo_recruiter2", password="DemoPass123!")
        Profile.objects.create(user=user, role=Profile.Role.EMPLOYER)

        call_command("demo_data")
        call_command("demo_data")
        self.assertEqual(JobPosting.objects.count(), 3)

    def test_demo_data_clear_flag(self):
        user = User.objects.create_user(username="demo_recruiter3", password="DemoPass123!")
        Profile.objects.create(user=user, role=Profile.Role.EMPLOYER)

        call_command("demo_data")
        call_command("demo_data", clear=True)
        self.assertEqual(JobPosting.objects.count(), 3)
