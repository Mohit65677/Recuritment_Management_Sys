from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class ConsentStatus(models.TextChoices):
    GIVEN = "GIVEN", "Given"
    NOT_GIVEN = "NOT_GIVEN", "Not Given"
    WITHDRAWN = "WITHDRAWN", "Withdrawn"


class CallOutcome(models.TextChoices):
    INTERESTED = "INTERESTED", "Interested"
    NOT_INTERESTED = "NOT_INTERESTED", "Not Interested"
    WRONG_NUMBER = "WRONG_NUMBER", "Wrong Number"
    NO_ANSWER = "NO_ANSWER", "No Answer"
    CALLBACK_REQUESTED = "CALLBACK_REQUESTED", "Callback Requested"
    VOICEMAIL = "VOICEMAIL", "Voicemail"


class CallLog(models.Model):
    applicant = models.ForeignKey("applicants.Applicant", on_delete=models.CASCADE, related_name="call_logs")
    consent_status = models.CharField(max_length=20, choices=ConsentStatus.choices, default=ConsentStatus.NOT_GIVEN)
    consent_recorded_at = models.DateTimeField(null=True, blank=True)
    opt_out_at = models.DateTimeField(null=True, blank=True)
    call_outcome = models.CharField(max_length=30, choices=CallOutcome.choices, null=True, blank=True)
    notes = models.TextField(blank=True)
    called_at = models.DateTimeField(auto_now_add=True)
    simulated_call = models.BooleanField(default=True, help_text="Indicates this is a simulated call record")

    class Meta:
        indexes = [
            models.Index(fields=["applicant"]),
            models.Index(fields=["consent_status"]),
            models.Index(fields=["call_outcome"]),
            models.Index(fields=["called_at"]),
        ]
        ordering = ["-called_at"]

    def clean(self):
        super().clean()
        # Prevent call logging if consent has been withdrawn or not given
        if self.call_outcome and self.consent_status in (ConsentStatus.NOT_GIVEN, ConsentStatus.WITHDRAWN):
            from django.core.exceptions import ValidationError
            raise ValidationError("Cannot record call outcome without valid consent.")

    def __str__(self):
        return f"Call to {self.applicant.full_name} - {self.get_call_outcome_display() or 'Pending'}"
