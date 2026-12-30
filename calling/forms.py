from django import forms
from django.core.exceptions import ValidationError
from .models import CallLog, ConsentStatus, CallOutcome


class ConsentRecordForm(forms.ModelForm):
    """Form to record consent for an applicant."""

    class Meta:
        model = CallLog
        fields = ["consent_status", "consent_recorded_at", "notes"]
        widgets = {
            "consent_status": forms.Select(attrs={"class": "form-select"}),
            "consent_recorded_at": forms.DateTimeInput(
                attrs={"class": "form-control", "type": "datetime-local"}
            ),
            "notes": forms.Textarea(
                attrs={"class": "form-control", "rows": 3, "placeholder": "Consent notes"}
            ),
        }

    def clean(self):
        cleaned_data = super().clean()
        consent_status = cleaned_data.get("consent_status")
        consent_recorded_at = cleaned_data.get("consent_recorded_at")

        if consent_status == ConsentStatus.GIVEN and not consent_recorded_at:
            cleaned_data["consent_recorded_at"] = ValidationError(
                "Consent timestamp is required when consent is given."
            )
        return cleaned_data


class OptOutForm(forms.ModelForm):
    """Form to record opt-out for an applicant."""

    class Meta:
        model = CallLog
        fields = ["opt_out_at", "notes"]
        widgets = {
            "opt_out_at": forms.DateTimeInput(
                attrs={"class": "form-control", "type": "datetime-local"}
            ),
            "notes": forms.Textarea(
                attrs={"class": "form-control", "rows": 3, "placeholder": "Opt-out notes"}
            ),
        }


class SimulateCallForm(forms.ModelForm):
    """Form to simulate a call and record the outcome."""

    class Meta:
        model = CallLog
        fields = ["call_outcome", "call_duration_seconds", "operator_notes"]
        widgets = {
            "call_outcome": forms.Select(attrs={"class": "form-select"}),
            "call_duration_seconds": forms.NumberInput(
                attrs={"class": "form-control", "min": 0, "placeholder": "Duration in seconds"}
            ),
            "operator_notes": forms.Textarea(
                attrs={"class": "form-control", "rows": 3, "placeholder": "Operator notes"}
            ),
        }

    def clean_call_outcome(self):
        outcome = self.cleaned_data.get("call_outcome")
        if not outcome:
            raise ValidationError("Call outcome is required.")
        return outcome

    def clean(self):
        cleaned_data = super().clean()
        # The view will enforce consent before allowing this form to save
        return cleaned_data
