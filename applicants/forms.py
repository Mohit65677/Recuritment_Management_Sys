from django import forms
from django.core.exceptions import ValidationError
from .models import Applicant, Application


class ApplicantForm(forms.ModelForm):
    class Meta:
        model = Applicant
        fields = [
            "full_name",
            "email",
            "phone",
            "location",
            "education",
            "skills",
            "experience_years",
            "applicant_category",
            "resume",
        ]
        widgets = {
            "full_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Full name"}),
            "email": forms.EmailInput(attrs={"class": "form-control", "placeholder": "email@example.com"}),
            "phone": forms.TextInput(attrs={"class": "form-control", "placeholder": "+919876543210"}),
            "location": forms.TextInput(attrs={"class": "form-control", "placeholder": "City, State"}),
            "education": forms.TextInput(attrs={"class": "form-control", "placeholder": "Highest qualification"}),
            "skills": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Comma-separated skills"}),
            "experience_years": forms.NumberInput(attrs={"class": "form-control", "min": 0, "max": 50}),
            "applicant_category": forms.Select(attrs={"class": "form-select"}),
            "resume": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }

    def clean_phone(self):
        phone = self.cleaned_data.get("phone", "").strip()
        if not phone:
            raise ValidationError("Phone number is required.")
        return phone

    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip().lower()
        if not email:
            raise ValidationError("Email is required.")
        # Check for duplicate email (excluding current instance on update)
        existing = Applicant.objects.filter(email__iexact=email)
        if self.instance and self.instance.pk:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise ValidationError(f"An applicant with email {email} already exists.")
        return email

    def clean_experience_years(self):
        value = self.cleaned_data.get("experience_required")
        if value is None:
            value = self.cleaned_data.get("experience_years")
        if value is not None and (value < 0 or value > 50):
            raise ValidationError("Experience must be between 0 and 50 years.")
        return value


class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = [
            "applicant",
            "job",
            "application_status",
            "screening_status",
            "screening_remarks",
            "shortlist_priority",
        ]
        widgets = {
            "applicant": forms.Select(attrs={"class": "form-select"}),
            "job": forms.Select(attrs={"class": "form-select"}),
            "application_status": forms.Select(attrs={"class": "form-select"}),
            "screening_status": forms.Select(attrs={"class": "form-select"}),
            "screening_remarks": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Screening remarks"}),
            "shortlist_priority": forms.NumberInput(attrs={"class": "form-control", "min": 0, "max": 10}),
        }

    def clean(self):
        cleaned_data = super().clean()
        applicant = cleaned_data.get("applicant")
        job = cleaned_data.get("job")

        # Prevent duplicate application for same applicant + job
        if applicant and job:
            existing = Application.objects.filter(applicant=applicant, job=job)
            if self.instance and self.instance.pk:
                existing = existing.exclude(pk=self.instance.pk)
            if existing.exists():
                raise ValidationError(
                    "An application for this applicant and job already exists."
                )

        return cleaned_data

    def clean_shortlist_priority(self):
        value = self.cleaned_data.get("shortlist_priority")
        if value is not None and (value < 0 or value > 10):
            raise ValidationError("Shortlist priority must be between 0 and 10.")
        return value


class ApplicationScreeningForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = [
            "application_status",
            "screening_status",
            "screening_remarks",
            "shortlist_priority",
        ]
        widgets = {
            "application_status": forms.Select(attrs={"class": "form-select"}),
            "screening_status": forms.Select(attrs={"class": "form-select"}),
            "screening_remarks": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "shortlist_priority": forms.NumberInput(attrs={"class": "form-control", "min": 0, "max": 10}),
        }

    def clean_shortlist_priority(self):
        value = self.cleaned_data.get("shortlist_priority")
        if value is not None and (value < 0 or value > 10):
            raise ValidationError("Shortlist priority must be between 0 and 10.")
        return value
