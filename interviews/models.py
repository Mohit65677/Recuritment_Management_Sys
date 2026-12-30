from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone


class InterviewMode(models.TextChoices):
    IN_PERSON = "IN_PERSON", "In Person"
    VIRTUAL = "VIRTUAL", "Virtual"
    PHONE = "PHONE", "Phone"


class InterviewStatus(models.TextChoices):
    SCHEDULED = "SCHEDULED", "Scheduled"
    CONFIRMED = "CONFIRMED", "Confirmed"
    RESCHEDULED = "RESCHEDULED", "Rescheduled"
    COMPLETED = "COMPLETED", "Completed"
    CANCELLED = "CANCELLED", "Cancelled"
    NO_SHOW = "NO_SHOW", "No Show"
    NO_RESPONSE = "NO_RESPONSE", "No Response"
    DECLINED = "DECLINED", "Declined"


class ConfirmationStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    CONFIRMED = "CONFIRMED", "Confirmed"
    DECLINED = "DECLINED", "Declined"
    NO_RESPONSE = "NO_RESPONSE", "No Response"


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
    rescheduled_from = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True, related_name="rescheduled_to")
    reschedule_count = models.PositiveIntegerField(default=0)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    cancellation_reason = models.TextField(blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["application"]),
            models.Index(fields=["interview_date"]),
            models.Index(fields=["interview_status"]),
            models.Index(fields=["interviewer"]),
            models.Index(fields=["confirmation_status"]),
        ]
        ordering = ["interview_date", "interview_time"]

    def clean(self):
        super().clean()

        # Prevent scheduling interview for non-shortlisted applications
        if self.application and self.application.shortlisted_at is None and self.interview_status in (
            InterviewStatus.SCHEDULED,
            InterviewStatus.RESCHEDULED,
        ):
            raise ValidationError("Interview can only be scheduled for shortlisted applications.")

        # Interviewer conflict detection: same interviewer cannot have two interviews at the same time
        if self.interviewer and self.interview_date and self.interview_time:
            conflicting = Interview.objects.filter(
                interviewer=self.interviewer,
                interview_date=self.interview_date,
                interview_time=self.interview_time,
            ).exclude(
                interview_status__in=[InterviewStatus.CANCELLED, InterviewStatus.NO_SHOW]
            )
            if self.pk:
                conflicting = conflicting.exclude(pk=self.pk)
            if conflicting.exists():
                raise ValidationError(
                    f"Interviewer {self.interviewer.user.username} already has an interview at this time."
                )

    def can_be_rescheduled(self):
        """Check if interview can be rescheduled."""
        return self.interview_status not in [
            InterviewStatus.COMPLETED,
            InterviewStatus.CANCELLED,
            InterviewStatus.NO_SHOW,
        ]

    def can_be_cancelled(self):
        """Check if interview can be cancelled."""
        return self.interview_status not in [
            InterviewStatus.COMPLETED,
            InterviewStatus.CANCELLED,
            InterviewStatus.NO_SHOW,
        ]

    def reschedule(self, new_date, new_time, new_mode=None, new_venue=None, new_interviewer=None):
        """Reschedule this interview, creating a new record linked to the old one."""
        if not self.can_be_rescheduled():
            raise ValidationError("This interview cannot be rescheduled.")

        # Mark current interview as rescheduled
        self.interview_status = InterviewStatus.RESCHEDULED
        self.save(update_fields=["interview_status", "updated_at"])

        # Create new interview record
        new_interview = Interview.objects.create(
            application=self.application,
            interview_date=new_date,
            interview_time=new_time,
            interview_mode=new_mode or self.interview_mode,
            venue_or_meeting_link=new_venue or self.venue_or_meeting_link,
            interviewer=new_interviewer or self.interviewer,
            interview_status=InterviewStatus.SCHEDULED,
            confirmation_status=ConfirmationStatus.PENDING,
            rescheduled_from=self,
            reschedule_count=self.reschedule_count + 1,
        )
        return new_interview

    def cancel(self, reason=""):
        """Cancel this interview."""
        if not self.can_be_cancelled():
            raise ValidationError("This interview cannot be cancelled.")
        self.interview_status = InterviewStatus.CANCELLED
        self.cancellation_reason = reason
        self.cancelled_at = timezone.now()
        self.save(update_fields=["interview_status", "cancellation_reason", "cancelled_at", "updated_at"])

    def confirm(self):
        """Mark interview as confirmed by candidate."""
        self.confirmation_status = ConfirmationStatus.CONFIRMED
        self.confirmed_at = timezone.now()
        if self.interview_status == InterviewStatus.SCHEDULED:
            self.interview_status = InterviewStatus.CONFIRMED
        self.save(update_fields=["confirmation_status", "confirmed_at", "interview_status", "updated_at"])

    def decline(self):
        """Mark interview as declined by candidate."""
        self.confirmation_status = ConfirmationStatus.DECLINED
        if self.interview_status == InterviewStatus.SCHEDULED:
            self.interview_status = InterviewStatus.DECLINED
        self.save(update_fields=["confirmation_status", "interview_status", "updated_at"])

    def mark_no_response(self):
        """Mark interview as no response from candidate."""
        self.confirmation_status = ConfirmationStatus.NO_RESPONSE
        if self.interview_status == InterviewStatus.SCHEDULED:
            self.interview_status = InterviewStatus.NO_RESPONSE
        self.save(update_fields=["confirmation_status", "interview_status", "updated_at"])

    def __str__(self):
        return f"Interview: {self.application.applicant.full_name} on {self.interview_date}"
