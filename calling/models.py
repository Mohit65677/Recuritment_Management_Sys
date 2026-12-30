from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta


class ConsentStatus(models.TextChoices):
    GIVEN = "GIVEN", "Given"
    NOT_GIVEN = "NOT_GIVEN", "Not Given"
    WITHDRAWN = "WITHDRAWN", "Withdrawn"


class CallOutcome(models.TextChoices):
    ANSWERED = "ANSWERED", "Answered"
    NO_ANSWER = "NO_ANSWER", "No Answer"
    BUSY = "BUSY", "Busy"
    INVALID_NUMBER = "INVALID_NUMBER", "Invalid Number"
    CALLBACK_REQUESTED = "CALLBACK_REQUESTED", "Callback Requested"
    INTERESTED = "INTERESTED", "Interested"
    NOT_INTERESTED = "NOT_INTERESTED", "Not Interested"


class CallLog(models.Model):
    MAX_CALLS_PER_DAY = 3
    MIN_HOURS_BETWEEN_CALLS = 2

    applicant = models.ForeignKey("applicants.Applicant", on_delete=models.CASCADE, related_name="call_logs")
    consent_status = models.CharField(max_length=20, choices=ConsentStatus.choices, default=ConsentStatus.NOT_GIVEN)
    consent_recorded_at = models.DateTimeField(null=True, blank=True)
    opt_out_at = models.DateTimeField(null=True, blank=True)
    call_outcome = models.CharField(max_length=30, choices=CallOutcome.choices, null=True, blank=True)
    notes = models.TextField(blank=True)
    called_at = models.DateTimeField(auto_now_add=True)
    simulated_call = models.BooleanField(default=True, help_text="Indicates this is a simulated call record")
    call_duration_seconds = models.PositiveIntegerField(null=True, blank=True, help_text="Simulated call duration in seconds")
    operator_notes = models.TextField(blank=True, help_text="Internal notes by the calling operator")

    class Meta:
        indexes = [
            models.Index(fields=["applicant"]),
            models.Index(fields=["consent_status"]),
            models.Index(fields=["call_outcome"]),
            models.Index(fields=["called_at"]),
            models.Index(fields=["opt_out_at"]),
        ]
        ordering = ["-called_at"]

    def clean(self):
        super().clean()

        # Prevent call logging if consent has been withdrawn or not given
        if self.call_outcome and self.consent_status in (ConsentStatus.NOT_GIVEN, ConsentStatus.WITHDRAWN):
            raise ValidationError("Cannot record call outcome without valid consent.")

        # Frequency restriction: no more than MAX_CALLS_PER_DAY calls per day per applicant
        if self.pk is None and self.applicant_id:  # Only on creation with applicant set
            today = timezone.now().date()
            today_calls = CallLog.objects.filter(
                applicant_id=self.applicant_id,
                called_at__date=today,
                call_outcome__isnull=False,  # Only count actual calls with outcomes
            ).count()
            if today_calls >= self.MAX_CALLS_PER_DAY:
                raise ValidationError(
                    f"Maximum {self.MAX_CALLS_PER_DAY} calls per day reached for this applicant."
                )

        # Frequency restriction: minimum hours between calls
        if self.pk is None and self.applicant_id:
            min_time = timezone.now() - timedelta(hours=self.MIN_HOURS_BETWEEN_CALLS)
            recent_call = CallLog.objects.filter(
                applicant_id=self.applicant_id,
                called_at__gte=min_time,
                call_outcome__isnull=False,  # Only count actual calls with outcomes
            ).exists()
            if recent_call:
                raise ValidationError(
                    f"Must wait at least {self.MIN_HOURS_BETWEEN_CALLS} hours between calls to the same applicant."
                )

    def can_be_called(self):
        """Check if this applicant can be called right now."""
        # Consent must be given and not withdrawn
        latest_log = CallLog.objects.filter(applicant=self.applicant).order_by("-called_at").first()
        if latest_log:
            if latest_log.consent_status == ConsentStatus.WITHDRAWN:
                return False, "Consent has been withdrawn."
            if latest_log.opt_out_at:
                return False, "Applicant has opted out."
            if latest_log.consent_status != ConsentStatus.GIVEN:
                return False, "Consent has not been given."

        # Frequency: max calls per day (only count actual calls with outcomes)
        today = timezone.now().date()
        today_calls = CallLog.objects.filter(
            applicant=self.applicant,
            called_at__date=today,
            call_outcome__isnull=False,
        ).count()
        if today_calls >= self.MAX_CALLS_PER_DAY:
            return False, f"Maximum {self.MAX_CALLS_PER_DAY} calls per day reached."

        # Frequency: min hours between calls (only count actual calls with outcomes)
        min_time = timezone.now() - timedelta(hours=self.MIN_HOURS_BETWEEN_CALLS)
        recent_call = CallLog.objects.filter(
            applicant=self.applicant,
            called_at__gte=min_time,
            call_outcome__isnull=False,
        ).exists()
        if recent_call:
            return False, f"Must wait at least {self.MIN_HOURS_BETWEEN_CALLS} hours between calls."

        return True, "Can be called."

    def __str__(self):
        return f"Call to {self.applicant.full_name} - {self.get_call_outcome_display() or 'Pending'}"
