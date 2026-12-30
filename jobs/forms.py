from django import forms
from django.core.exceptions import ValidationError
from .models import JobPosting


class JobPostingForm(forms.ModelForm):
    class Meta:
        model = JobPosting
        fields = [
            "title",
            "description",
            "department",
            "location",
            "employment_type",
            "required_skills",
            "experience_required",
            "salary_range",
            "source",
            "external_reference",
            "posting_url",
            "posting_status",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Python Developer"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4, "placeholder": "Job description"}),
            "department": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Engineering"}),
            "location": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Bangalore"}),
            "employment_type": forms.Select(attrs={"class": "form-select"}),
            "required_skills": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Comma-separated skills"}),
            "experience_required": forms.NumberInput(attrs={"class": "form-control", "min": 0, "max": 30}),
            "salary_range": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. 10-15 LPA"}),
            "source": forms.Select(attrs={"class": "form-select"}),
            "external_reference": forms.TextInput(attrs={"class": "form-control", "placeholder": "External reference ID"}),
            "posting_url": forms.URLInput(attrs={"class": "form-control", "placeholder": "https://indeed.com/job/123"}),
            "posting_status": forms.Select(attrs={"class": "form-select"}),
        }

    def clean_experience_required(self):
        value = self.cleaned_data.get("experience_required")
        if value is not None and (value < 0 or value > 30):
            raise ValidationError("Experience required must be between 0 and 30 years.")
        return value

    def clean_title(self):
        title = self.cleaned_data.get("title", "").strip()
        if not title:
            raise ValidationError("Job title is required.")
        return title
