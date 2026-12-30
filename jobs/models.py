from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class JobPosting(models.Model):
    class EmploymentType(models.TextChoices):
        FULL_TIME = "FULL_TIME", "Full Time"
        PART_TIME = "PART_TIME", "Part Time"
        CONTRACT = "CONTRACT", "Contract"
        INTERNSHIP = "INTERNSHIP", "Internship"

    class Source(models.TextChoices):
        INDEED = "INDEED", "Indeed"
        PORTAL = "PORTAL", "Job Portal"
        REFERRAL = "REFERRAL", "Referral"
        DIRECT = "DIRECT", "Direct"

    class PostingStatus(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        ACTIVE = "ACTIVE", "Active"
        CLOSED = "CLOSED", "Closed"
        ARCHIVED = "ARCHIVED", "Archived"

    title = models.CharField(max_length=200)
    description = models.TextField()
    department = models.CharField(max_length=100)
    location = models.CharField(max_length=200)
    employment_type = models.CharField(max_length=20, choices=EmploymentType.choices, default=EmploymentType.FULL_TIME)
    required_skills = models.TextField(blank=True, help_text="Comma-separated skills")
    experience_required = models.PositiveIntegerField(default=0, validators=[MinValueValidator(0), MaxValueValidator(30)])
    salary_range = models.CharField(max_length=100, blank=True)
    source = models.CharField(max_length=20, choices=Source.choices, default=Source.PORTAL)
    posting_date = models.DateField(auto_now_add=True)
    external_reference = models.CharField(max_length=100, blank=True, help_text="External job board reference ID")
    posting_url = models.URLField(blank=True)
    posting_status = models.CharField(max_length=20, choices=PostingStatus.choices, default=PostingStatus.DRAFT)
    created_by = models.ForeignKey("accounts.Profile", on_delete=models.SET_NULL, null=True, related_name="job_postings")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["posting_status"]),
            models.Index(fields=["department"]),
            models.Index(fields=["location"]),
            models.Index(fields=["external_reference"]),
        ]
        ordering = ["-posting_date"]

    def __str__(self):
        return f"{self.title} - {self.get_posting_status_display()}"
