from django.test import TestCase, Client
from django.urls import reverse
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.contrib.auth.models import User

from accounts.models import Profile
from .models import Applicant, Application, ApplicantCategory
from .forms import ApplicantForm, ApplicationForm, ApplicationScreeningForm
from jobs.models import JobPosting


class ApplicantModelTest(TestCase):
    """Tests for Applicant model fields, choices, and constraints."""

    def setUp(self):
        self.applicant = Applicant.objects.create(
            full_name="Ravi Kumar",
            email="ravi@example.com",
            phone="+919876543210",
            location="Bangalore",
            education="B.Tech Computer Science",
            skills="Python, Django, SQL",
            experience_years=3,
            applicant_category=ApplicantCategory.TECH,
        )

    def test_applicant_creation(self):
        self.assertEqual(self.applicant.full_name, "Ravi Kumar")
        self.assertEqual(self.applicant.email, "ravi@example.com")
        self.assertEqual(self.applicant.phone, "+919876543210")
        self.assertIsNotNone(self.applicant.created_at)

    def test_applicant_category_choices(self):
        self.assertEqual(ApplicantCategory.TECH, "TECH")
        self.assertEqual(ApplicantCategory.SALES, "SALES")
        self.assertEqual(ApplicantCategory.OTHER, "OTHER")

    def test_duplicate_email_rejected(self):
        with self.assertRaises(ValidationError):
            dup = Applicant(
                full_name="Ravi Duplicate",
                email="ravi@example.com",
                phone="+919123456789",
            )
            dup.full_clean()

    def test_duplicate_phone_rejected(self):
        with self.assertRaises(ValidationError):
            dup = Applicant(
                full_name="Someone Else",
                email="other@example.com",
                phone="+919876543210",
            )
            dup.full_clean()

    def test_experience_years_validation(self):
        applicant = Applicant(
            full_name="Test",
            email="test@example.com",
            phone="+919000000001",
            experience_years=60,
        )
        with self.assertRaises(ValidationError):
            applicant.full_clean()

    def test_applicant_str(self):
        self.assertIn("Ravi Kumar", str(self.applicant))


class ApplicationModelTest(TestCase):
    """Tests for Application model including new statuses."""

    def setUp(self):
        self.user = User.objects.create_user(username="emp", password="pass")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.job = JobPosting.objects.create(
            title="Dev Role",
            description="Dev work",
            department="Engineering",
            location="Bangalore",
            created_by=self.profile,
        )
        self.applicant = Applicant.objects.create(
            full_name="Priya Sharma",
            email="priya@example.com",
            phone="+919876543211",
        )

    def test_application_creation(self):
        app = Application.objects.create(
            applicant=self.applicant,
            job=self.job,
            application_status=Application.ApplicationStatus.APPLIED,
            screening_status=Application.ScreeningStatus.PENDING,
            shortlist_priority=1,
        )
        self.assertEqual(app.applicant, self.applicant)
        self.assertEqual(app.job, self.job)
        self.assertIsNotNone(app.applied_at)

    def test_duplicate_application_prevented(self):
        Application.objects.create(
            applicant=self.applicant,
            job=self.job,
        )
        with self.assertRaises(Exception):
            Application.objects.create(
                applicant=self.applicant,
                job=self.job,
            )

    def test_application_status_choices(self):
        self.assertEqual(Application.ApplicationStatus.APPLIED, "APPLIED")
        self.assertEqual(Application.ApplicationStatus.REVIEWING, "REVIEWING")
        self.assertEqual(Application.ApplicationStatus.ON_HOLD, "ON_HOLD")
        self.assertEqual(Application.ApplicationStatus.NOT_SHORTLISTED, "NOT_SHORTLISTED")
        self.assertEqual(Application.ApplicationStatus.WITHDRAWN, "WITHDRAWN")

    def test_on_hold_status(self):
        app = Application.objects.create(
            applicant=self.applicant,
            job=self.job,
            application_status=Application.ApplicationStatus.ON_HOLD,
        )
        self.assertEqual(app.application_status, Application.ApplicationStatus.ON_HOLD)

    def test_not_shortlisted_status(self):
        app = Application.objects.create(
            applicant=self.applicant,
            job=self.job,
            application_status=Application.ApplicationStatus.NOT_SHORTLISTED,
        )
        self.assertEqual(app.application_status, Application.ApplicationStatus.NOT_SHORTLISTED)

    def test_application_str(self):
        app = Application.objects.create(applicant=self.applicant, job=self.job)
        self.assertIn("Priya Sharma", str(app))
        self.assertIn("Dev Role", str(app))


class ApplicantFormTest(TestCase):
    """Tests for ApplicantForm validation."""

    def test_valid_form(self):
        form_data = {
            "full_name": "Test User",
            "email": "test@example.com",
            "phone": "+919876543210",
            "location": "Bangalore",
            "education": "B.Tech",
            "skills": "Python, Django",
            "experience_years": 3,
            "applicant_category": ApplicantCategory.TECH,
        }
        form = ApplicantForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_form_duplicate_email(self):
        Applicant.objects.create(
            full_name="Existing",
            email="existing@example.com",
            phone="+919876543210",
        )
        form_data = {
            "full_name": "New User",
            "email": "existing@example.com",
            "phone": "+919999999999",
        }
        form = ApplicantForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    def test_form_missing_phone(self):
        form_data = {
            "full_name": "Test User",
            "email": "test@example.com",
            "phone": "",
        }
        form = ApplicantForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("phone", form.errors)

    def test_form_experience_out_of_range(self):
        form_data = {
            "full_name": "Test User",
            "email": "test@example.com",
            "phone": "+919876543210",
            "experience_years": 60,
        }
        form = ApplicantForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("experience_years", form.errors)


class ApplicationFormTest(TestCase):
    """Tests for ApplicationForm validation."""

    def setUp(self):
        self.user = User.objects.create_user(username="emp", password="pass")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.job = JobPosting.objects.create(
            title="Dev Role",
            description="Dev work",
            department="Engineering",
            location="Bangalore",
            created_by=self.profile,
        )
        self.applicant = Applicant.objects.create(
            full_name="Priya Sharma",
            email="priya@example.com",
            phone="+919876543211",
        )

    def test_valid_form(self):
        form_data = {
            "applicant": self.applicant.pk,
            "job": self.job.pk,
            "application_status": Application.ApplicationStatus.APPLIED,
            "screening_status": Application.ScreeningStatus.PENDING,
            "screening_remarks": "Good candidate",
            "shortlist_priority": 5,
        }
        form = ApplicationForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_duplicate_application(self):
        Application.objects.create(
            applicant=self.applicant,
            job=self.job,
        )
        form_data = {
            "applicant": self.applicant.pk,
            "job": self.job.pk,
            "application_status": Application.ApplicationStatus.APPLIED,
            "screening_status": Application.ScreeningStatus.PENDING,
        }
        form = ApplicationForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("__all__", form.errors)

    def test_shortlist_priority_out_of_range(self):
        form_data = {
            "applicant": self.applicant.pk,
            "job": self.job.pk,
            "application_status": Application.ApplicationStatus.APPLIED,
            "screening_status": Application.ScreeningStatus.PENDING,
            "shortlist_priority": 15,
        }
        form = ApplicationForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("shortlist_priority", form.errors)


class ApplicantCRUDTest(TestCase):
    """Tests for Applicant CRUD views."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="recruiter", password="TestPass123!")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.client.login(username="recruiter", password="TestPass123!")

        self.applicant = Applicant.objects.create(
            full_name="Ravi Kumar",
            email="ravi@example.com",
            phone="+919876543210",
            location="Bangalore",
            experience_years=3,
            applicant_category=ApplicantCategory.TECH,
        )

    def test_applicant_list_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("applicants:applicant_list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_applicant_list_view(self):
        response = self.client.get(reverse("applicants:applicant_list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "applicants/applicant_list.html")
        self.assertContains(response, "Ravi Kumar")

    def test_applicant_detail_view(self):
        response = self.client.get(reverse("applicants:applicant_detail", kwargs={"pk": self.applicant.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "applicants/applicant_detail.html")
        self.assertContains(response, "Ravi Kumar")

    def test_applicant_detail_404(self):
        response = self.client.get(reverse("applicants:applicant_detail", kwargs={"pk": 99999}))
        self.assertEqual(response.status_code, 404)

    def test_applicant_register_get(self):
        response = self.client.get(reverse("applicants:applicant_register"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "applicants/applicant_form.html")

    def test_applicant_register_post_valid(self):
        response = self.client.post(
            reverse("applicants:applicant_register"),
            {
                "full_name": "Priya Sharma",
                "email": "priya@example.com",
                "phone": "+919876543211",
                "location": "Delhi",
                "education": "M.Tech",
                "skills": "Java, Spring",
                "experience_years": 5,
                "applicant_category": ApplicantCategory.TECH,
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Applicant.objects.filter(email="priya@example.com").exists())

    def test_applicant_register_post_duplicate_email(self):
        response = self.client.post(
            reverse("applicants:applicant_register"),
            {
                "full_name": "Duplicate",
                "email": "ravi@example.com",
                "phone": "+919999999999",
            },
        )
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    def test_applicant_update_get(self):
        response = self.client.get(reverse("applicants:applicant_update", kwargs={"pk": self.applicant.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "applicants/applicant_form.html")

    def test_applicant_update_post_valid(self):
        response = self.client.post(
            reverse("applicants:applicant_update", kwargs={"pk": self.applicant.pk}),
            {
                "full_name": "Ravi Kumar Updated",
                "email": "ravi@example.com",
                "phone": "+919876543210",
                "location": "Bangalore",
                "education": "B.Tech",
                "skills": "Python, Django",
                "experience_years": 4,
                "applicant_category": ApplicantCategory.TECH,
            },
        )
        self.assertEqual(response.status_code, 302)
        self.applicant.refresh_from_db()
        self.assertEqual(self.applicant.full_name, "Ravi Kumar Updated")
        self.assertEqual(self.applicant.experience_years, 4)


class ApplicationCRUDTest(TestCase):
    """Tests for Application create and screening views."""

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
            full_name="Priya Sharma",
            email="priya@example.com",
            phone="+919876543211",
        )

    def test_application_create_get(self):
        response = self.client.get(reverse("applicants:application_create"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "applicants/application_form.html")

    def test_application_create_post_valid(self):
        response = self.client.post(
            reverse("applicants:application_create"),
            {
                "applicant": self.applicant.pk,
                "job": self.job.pk,
                "application_status": Application.ApplicationStatus.APPLIED,
                "screening_status": Application.ScreeningStatus.PENDING,
                "screening_remarks": "Good candidate",
                "shortlist_priority": 5,
            },
        )
        self.assertEqual(response.status_code, 302)
        app = Application.objects.get(applicant=self.applicant, job=self.job)
        self.assertEqual(app.shortlist_priority, 5)
        self.assertIsNotNone(app.shortlisted_at)

    def test_application_create_post_duplicate(self):
        Application.objects.create(applicant=self.applicant, job=self.job)
        response = self.client.post(
            reverse("applicants:application_create"),
            {
                "applicant": self.applicant.pk,
                "job": self.job.pk,
                "application_status": Application.ApplicationStatus.APPLIED,
                "screening_status": Application.ScreeningStatus.PENDING,
            },
        )
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertFalse(form.is_valid())

    def test_application_screening_get(self):
        app = Application.objects.create(applicant=self.applicant, job=self.job)
        response = self.client.get(reverse("applicants:application_screening", kwargs={"pk": app.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "applicants/application_screening.html")

    def test_application_screening_post_valid(self):
        app = Application.objects.create(applicant=self.applicant, job=self.job)
        response = self.client.post(
            reverse("applicants:application_screening", kwargs={"pk": app.pk}),
            {
                "application_status": Application.ApplicationStatus.ON_HOLD,
                "screening_status": Application.ScreeningStatus.PASSED,
                "screening_remarks": "Strong candidate, on hold for budget",
                "shortlist_priority": 8,
            },
        )
        self.assertEqual(response.status_code, 302)
        app.refresh_from_db()
        self.assertEqual(app.application_status, Application.ApplicationStatus.ON_HOLD)
        self.assertEqual(app.screening_status, Application.ScreeningStatus.PASSED)
        self.assertEqual(app.shortlist_priority, 8)
        self.assertIsNotNone(app.shortlisted_at)

    def test_application_screening_remove_shortlist(self):
        app = Application.objects.create(
            applicant=self.applicant,
            job=self.job,
            shortlist_priority=5,
        )
        app.shortlisted_at = None
        app.save()
        response = self.client.post(
            reverse("applicants:application_screening", kwargs={"pk": app.pk}),
            {
                "application_status": Application.ApplicationStatus.NOT_SHORTLISTED,
                "screening_status": Application.ScreeningStatus.FAILED,
                "screening_remarks": "Not a fit",
                "shortlist_priority": 0,
            },
        )
        self.assertEqual(response.status_code, 302)
        app.refresh_from_db()
        self.assertEqual(app.application_status, Application.ApplicationStatus.NOT_SHORTLISTED)
        self.assertEqual(app.screening_status, Application.ScreeningStatus.FAILED)
        self.assertEqual(app.shortlist_priority, 0)
        self.assertIsNone(app.shortlisted_at)


class ApplicantFilterTest(TestCase):
    """Tests for search and filtering on applicant list."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username="recruiter", password="TestPass123!")
        self.profile = Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.client.login(username="recruiter", password="TestPass123!")

        Applicant.objects.create(
            full_name="Ravi Kumar",
            email="ravi@example.com",
            phone="+919876543210",
            location="Bangalore",
            skills="Python, Django",
            experience_years=3,
            applicant_category=ApplicantCategory.TECH,
        )
        Applicant.objects.create(
            full_name="Priya Sharma",
            email="priya@example.com",
            phone="+919876543211",
            location="Delhi",
            skills="Java, Spring",
            experience_years=5,
            applicant_category=ApplicantCategory.SALES,
        )
        Applicant.objects.create(
            full_name="Amit Singh",
            email="amit@example.com",
            phone="+919876543212",
            location="Bangalore",
            skills="Python, React",
            experience_years=2,
            applicant_category=ApplicantCategory.TECH,
        )

    def test_applicant_list_search_by_name(self):
        response = self.client.get(reverse("applicants:applicant_list") + "?search=Ravi")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ravi Kumar")
        self.assertNotContains(response, "Priya Sharma")

    def test_applicant_list_search_by_email(self):
        response = self.client.get(reverse("applicants:applicant_list") + "?search=priya@example.com")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Priya Sharma")
        self.assertNotContains(response, "Ravi Kumar")

    def test_applicant_list_search_by_phone(self):
        response = self.client.get(reverse("applicants:applicant_list") + "?search=9876543212")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Amit Singh")
        self.assertNotContains(response, "Ravi Kumar")

    def test_applicant_list_filter_by_category(self):
        response = self.client.get(reverse("applicants:applicant_list") + "?category=SALES")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Priya Sharma")
        self.assertNotContains(response, "Ravi Kumar")

    def test_applicant_list_filter_by_location(self):
        response = self.client.get(reverse("applicants:applicant_list") + "?location=Bangalore")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ravi Kumar")
        self.assertContains(response, "Amit Singh")
        self.assertNotContains(response, "Priya Sharma")

    def test_applicant_list_filter_by_skills(self):
        response = self.client.get(reverse("applicants:applicant_list") + "?skills=React")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Amit Singh")
        self.assertNotContains(response, "Ravi Kumar")

    def test_applicant_list_filter_by_experience(self):
        response = self.client.get(reverse("applicants:applicant_list") + "?experience=4")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Priya Sharma")
        self.assertNotContains(response, "Amit Singh")

    def test_applicant_list_category_counts(self):
        response = self.client.get(reverse("applicants:applicant_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Technology")
        self.assertContains(response, "Sales")

    def test_applicant_list_pagination(self):
        # Create 15 applicants to test pagination
        for i in range(15):
            Applicant.objects.create(
                full_name=f"Applicant {i}",
                email=f"applicant{i}@example.com",
                phone=f"+9198765432{i:02d}",
                location="Bangalore",
                experience_years=1,
                applicant_category=ApplicantCategory.OTHER,
            )
        response = self.client.get(reverse("applicants:applicant_list"))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["page_obj"].has_other_pages())
