from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError


class InterviewMode(models.TextChoices):
    IN_PERSON = "IN_PERSON", "In Person"
    VIRTUAL = "VIRTUAL", "Virtual"
    PHONE = "PHONE", "Phone"


class InterviewStatus(models.TextChoices):
    SCHEDULED = "SCHEDULED", "Scheduled"
    CONFIRMED = "CONFIRMED", "Confirmed"
    COMPLETED = "COMPLETED", "Completed"
    CANCELLED = "CANCELLED", "Cancelled"
    NO_SHOW = "NO_SHOW", "No Show"


class ConfirmationStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    CONFIRMED = "CONFIRMED", "Confirmed"
    DECLINED = "DECLINED", "Declined"


class Interview(models.Model):
    application = models.ForeignKey("applicants.Application", on_delete=models.CASCADE, related_name="interviews")
    interview_date = models.DateField()
    interview_time = models.TimeField()
    interview_mode = models.CharField(max_length=20, choices=InterviewMode.choices, default=InterviewMode.VIRTUAL)
    venue_or_meeting_link = models.CharField(max_length=500, blank=True)
    interviewer = models.ForeignKey("accounts.Profile", on_delete=models.SET_NULL, null=True, related_name="interviews_conducted")
    interview_status = models.CharField(max_length=20, choices=InterviewStatus.choices, default=InterviewStatus.SCHEDULED)
    confirmation_status = models.CharField(max_length=20, choices=ConfirmationStatus.choices, default=ConfirmationStatus.PENDING)
    feedback = models.TextField(blank=True)
    rating = models.PositiveIntegerField(null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(5)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["application"]),
            models.Index(fields=["interview_date"]),
            models.Index(fields=["interview_status"]),
            models.Index(fields=["interviewer"]),
        ]
        ordering = ["interview_date", "interview_time"]

    def clean(self):
        super().clean()
        # Prevent scheduling interview for non-shortlisted applications
        if self.application.shortlisted_at is None and self.interview_status == "SCHEDULED":
            raise ValidationError("Interview can only be scheduled for shortlisted applications.")

    def __str__(self):
        return f"Interview: {self.application.applicant.full_name} on {self.interview_date}"
