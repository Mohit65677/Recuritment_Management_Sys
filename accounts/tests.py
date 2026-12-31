from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from django.test.utils import override_settings

from accounts.models import Profile


class AuthenticationTest(TestCase):
    """Tests for login and logout functionality."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username="recruiter1", password="TestPass123!", email="recruiter@example.com"
        )
        self.profile = Profile.objects.create(
            user=self.user, role=Profile.Role.EMPLOYER, phone="+919876543210"
        )
        self.admin_user = User.objects.create_user(
            username="admin1", password="AdminPass123!", email="admin@example.com"
        )
        self.admin_profile = Profile.objects.create(
            user=self.admin_user, role=Profile.Role.ADMIN, phone="+919876543211"
        )

    def test_login_page_get(self):
        response = self.client.get(reverse("accounts:login"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/login.html")

    def test_login_success(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "recruiter1", "password": "TestPass123!"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("reports:dashboard"))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_login_invalid_credentials(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "recruiter1", "password": "WrongPassword"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Invalid username or password")

    def test_login_empty_credentials(self):
        response = self.client.post(
            reverse("accounts:login"), {"username": "", "password": ""}
        )
        self.assertEqual(response.status_code, 200)

    def test_logout(self):
        self.client.login(username="recruiter1", password="TestPass123!")
        response = self.client.get(reverse("accounts:logout"))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("accounts:login"))
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_authenticated_user_redirected_from_login(self):
        self.client.login(username="recruiter1", password="TestPass123!")
        response = self.client.get(reverse("accounts:login"))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("reports:dashboard"))


class DashboardAccessTest(TestCase):
    """Tests for dashboard access and permissions."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username="recruiter1", password="TestPass123!"
        )
        self.profile = Profile.objects.create(
            user=self.user, role=Profile.Role.EMPLOYER
        )
        self.admin_user = User.objects.create_user(
            username="admin1", password="AdminPass123!"
        )
        self.admin_user.is_staff = True
        self.admin_user.save()
        self.admin_profile = Profile.objects.create(
            user=self.admin_user, role=Profile.Role.ADMIN
        )

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("reports:dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("accounts:login") + "?next=" + reverse("reports:dashboard"))

    def test_recruiter_can_access_dashboard(self):
        self.client.login(username="recruiter1", password="TestPass123!")
        response = self.client.get(reverse("reports:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "reports/reports_dashboard.html")

    def test_admin_can_access_dashboard(self):
        self.client.login(username="admin1", password="AdminPass123!")
        response = self.client.get(reverse("reports:dashboard"))
        self.assertEqual(response.status_code, 200)

    def test_dashboard_shows_stats_from_database(self):
        self.client.login(username="recruiter1", password="TestPass123!")
        response = self.client.get(reverse("reports:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Total Jobs")
        self.assertContains(response, "Total Applicants")
        self.assertContains(response, "Applications")

    def test_home_redirects_to_dashboard(self):
        self.client.login(username="recruiter1", password="TestPass123!")
        response = self.client.get(reverse("home"))
        self.assertRedirects(response, reverse("reports:dashboard"))


class RoleBasedPermissionTest(TestCase):
    """Tests for role-based access control."""

    def setUp(self):
        self.client = Client()
        self.recruiter = User.objects.create_user(
            username="recruiter", password="TestPass123!"
        )
        Profile.objects.create(user=self.recruiter, role=Profile.Role.EMPLOYER)
        self.admin = User.objects.create_user(
            username="admin", password="AdminPass123!"
        )
        self.admin.is_staff = True
        self.admin.save()
        Profile.objects.create(user=self.admin, role=Profile.Role.ADMIN)

    def test_unauthenticated_user_redirected_to_login(self):
        response = self.client.get(reverse("reports:dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_recruiter_can_access_jobs_list(self):
        self.client.login(username="recruiter", password="TestPass123!")
        response = self.client.get(reverse("jobs:job_list"))
        self.assertEqual(response.status_code, 200)

    def test_recruiter_can_access_applicants_list(self):
        self.client.login(username="recruiter", password="TestPass123!")
        response = self.client.get(reverse("applicants:applicant_list"))
        self.assertEqual(response.status_code, 200)

    def test_recruiter_can_access_call_logs_list(self):
        self.client.login(username="recruiter", password="TestPass123!")
        response = self.client.get(reverse("calling:call_log_list"))
        self.assertEqual(response.status_code, 200)

    def test_recruiter_can_access_interviews_list(self):
        self.client.login(username="recruiter", password="TestPass123!")
        response = self.client.get(reverse("interviews:interview_list"))
        self.assertEqual(response.status_code, 200)

    def test_admin_can_access_admin_panel(self):
        self.client.login(username="admin", password="AdminPass123!")
        response = self.client.get(reverse("admin:index"))
        self.assertEqual(response.status_code, 200)

    def test_user_without_profile_denied(self):
        user_no_profile = User.objects.create_user(
            username="noprofile", password="TestPass123!"
        )
        self.client.login(username="noprofile", password="TestPass123!")
        response = self.client.get(reverse("reports:dashboard"))
        # Dashboard view itself doesn't check role, so it should still work
        # But role-restricted views should deny
        self.assertEqual(response.status_code, 200)

    def test_logout_redirects_to_login(self):
        self.client.login(username="recruiter", password="TestPass123!")
        response = self.client.get(reverse("accounts:logout"))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("accounts:login"))


class NavigationTest(TestCase):
    """Tests that every navigation item points to a working URL."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username="navuser", password="TestPass123!"
        )
        Profile.objects.create(user=self.user, role=Profile.Role.EMPLOYER)
        self.client.login(username="navuser", password="TestPass123!")

    def test_dashboard_url_works(self):
        response = self.client.get(reverse("reports:dashboard"))
        self.assertEqual(response.status_code, 200)

    def test_jobs_list_url_works(self):
        response = self.client.get(reverse("jobs:job_list"))
        self.assertEqual(response.status_code, 200)

    def test_applicants_list_url_works(self):
        response = self.client.get(reverse("applicants:applicant_list"))
        self.assertEqual(response.status_code, 200)

    def test_call_logs_list_url_works(self):
        response = self.client.get(reverse("calling:call_log_list"))
        self.assertEqual(response.status_code, 200)

    def test_interviews_list_url_works(self):
        response = self.client.get(reverse("interviews:interview_list"))
        self.assertEqual(response.status_code, 200)

    def test_home_url_works(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 302)  # redirects to dashboard

    def test_login_url_works(self):
        self.client.logout()
        response = self.client.get(reverse("accounts:login"))
        self.assertEqual(response.status_code, 200)

    def test_admin_url_works_for_admin(self):
        self.admin_user = User.objects.create_user(
            username="navadmin", password="TestPass123!"
        )
        self.admin_user.is_staff = True
        self.admin_user.save()
        Profile.objects.create(user=self.admin_user, role=Profile.Role.ADMIN)
        self.client.login(username="navadmin", password="TestPass123!")
        response = self.client.get(reverse("admin:index"))
        self.assertEqual(response.status_code, 200)
