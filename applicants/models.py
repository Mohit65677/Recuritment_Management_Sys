from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError


class ApplicantCategory(models.TextChoices):
    TECH = "TECH", "Technology"
    SALES = "SALES", "Sales"
    MARKETING = "MARKETING", "Marketing"
    HR = "HR", "Human Resources"
    FINANCE = "FINANCE", "Finance"
    OPERATIONS = "OPERATIONS", "Operations"
    OTHER = "OTHER", "Other"


class ApplicantStatus(models.TextChoices):
    NEW = "NEW", "New"
    SCREENING = "SCREENING", "Screening"
    SHORTLISTED = "SHORTLISTED", "Shortlisted"
    INTERVIEWING = "INTERVIEWING", "Interviewing"
    OFFERED = "OFFERED", "Offered"
    HIRED = "HIRED", "Hired"
    REJECTED = "REJECTED", "Rejected"


class Applicant(models.Model):
    full_name = models.CharField(max_length=200)
    email = models.EmailField(max_length=254)
    phone = models.CharField(max_length=20, help_text="Indian mobile number")
    location = models.CharField(max_length=200, blank=True)
    education = models.CharField(max_length=200, blank=True)
    skills = models.TextField(blank=True, help_text="Comma-separated skills")
    experience_years = models.PositiveIntegerField(default=0, validators=[MinValueValidator(0), MaxValueValidator(50)])
    applicant_category = models.CharField(max_length=20, choices=ApplicantCategory.choices, default=ApplicantCategory.OTHER)
    resume = models.FileField(upload_to="resumes/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["phone"]),
            models.Index(fields=["applicant_category"]),
        ]
        ordering = ["-created_at"]

    def clean(self):
        super().clean()
        # Normalized duplicate applicant detection: flag exact email or phone matches
        existing = Applicant.objects.filter(email=self.email)
        if self.pk:
            existing = existing.exclude(pk=self.pk)
        if existing.exists():
            raise ValidationError({"email": f"An applicant with email {self.email} already exists."})
        existing_phone = Applicant.objects.filter(phone=self.phone)
        if self.pk:
            existing_phone = existing_phone.exclude(pk=self.pk)
        if existing_phone.exists():
            raise ValidationError({"phone": f"An applicant with phone {self.phone} already exists."})

    def __str__(self):
        return f"{self.full_name} ({self.email})"


class Application(models.Model):
    class ApplicationStatus(models.TextChoices):
        APPLIED = "APPLIED", "Applied"
        REVIEWING = "REVIEWING", "Reviewing"
        ON_HOLD = "ON_HOLD", "On Hold"
        NOT_SHORTLISTED = "NOT_SHORTLISTED", "Not Shortlisted"
        WITHDRAWN = "WITHDRAWN", "Withdrawn"

    class ScreeningStatus(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PASSED = "PASSED", "Passed"
        FAILED = "FAILED", "Failed"

    applicant = models.ForeignKey(Applicant, on_delete=models.CASCADE, related_name="applications")
    job = models.ForeignKey("jobs.JobPosting", on_delete=models.CASCADE, related_name="applications")
    applied_at = models.DateTimeField(auto_now_add=True)
    application_status = models.CharField(max_length=20, choices=ApplicationStatus.choices, default=ApplicationStatus.APPLIED)
    screening_status = models.CharField(max_length=20, choices=ScreeningStatus.choices, default=ScreeningStatus.PENDING)
    screening_remarks = models.TextField(blank=True)
    shortlist_priority = models.PositiveIntegerField(default=0, validators=[MinValueValidator(0), MaxValueValidator(10)])
    shortlisted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["applicant", "job"]),
            models.Index(fields=["application_status"]),
            models.Index(fields=["screening_status"]),
        ]
        constraints = [
            models.UniqueConstraint(fields=["applicant", "job"], name="unique_application_per_job"),
        ]
        ordering = ["-applied_at"]

    def __str__(self):
        return f"{self.applicant.full_name} -> {self.job.title}"
