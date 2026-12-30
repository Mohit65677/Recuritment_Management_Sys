from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Interview, InterviewMode, InterviewStatus


class InterviewForm(forms.ModelForm):
    class Meta:
        model = Interview
        fields = [
            "application",
            "interview_date",
            "interview_time",
            "interview_mode",
            "venue_or_meeting_link",
            "interviewer",
            "interview_status",
            "confirmation_status",
            "feedback",
            "rating",
        ]
        widgets = {
            "application": forms.Select(attrs={"class": "form-select"}),
            "interview_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "interview_time": forms.TimeInput(attrs={"class": "form-control", "type": "time"}),
            "interview_mode": forms.Select(attrs={"class": "form-select"}),
            "venue_or_meeting_link": forms.URLInput(attrs={"class": "form-control", "placeholder": "Venue or meeting link"}),
            "interviewer": forms.Select(attrs={"class": "form-select"}),
            "interview_status": forms.Select(attrs={"class": "form-select"}),
            "confirmation_status": forms.Select(attrs={"class": "form-select"}),
            "feedback": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Interview feedback"}),
            "rating": forms.NumberInput(attrs={"class": "form-control", "min": 1, "max": 5}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only show shortlisted applications for scheduling
        from applicants.models import Application
        self.fields["application"].queryset = Application.objects.filter(
            shortlist_priority__gt=0
        ).select_related("applicant", "job")
        self.fields["interviewer"].queryset = __import__("accounts.models", fromlist=["Profile"]).Profile.objects.all()

    def clean_interview_date(self):
        date = self.cleaned_data.get("interview_date")
        if date and date < timezone.now().date():
            raise ValidationError("Interview date cannot be in the past.")
        return date

    def clean(self):
        cleaned_data = super().clean()
        interview_date = cleaned_data.get("interview_date")
        interview_time = cleaned_data.get("interview_time")
        interviewer = cleaned_data.get("interviewer")

        if interviewer and interview_date and interview_time:
            conflicting = Interview.objects.filter(
                interviewer=interviewer,
                interview_date=interview_date,
                interview_time=interview_time,
            ).exclude(
                interview_status__in=[InterviewStatus.CANCELLED, InterviewStatus.NO_SHOW]
            )
            if self.instance and self.instance.pk:
                conflicting = conflicting.exclude(pk=self.instance.pk)
            if conflicting.exists():
                raise ValidationError(
                    f"Interviewer {interviewer.user.username} already has an interview at this time."
                )

        return cleaned_data


class InterviewRescheduleForm(forms.ModelForm):
    class Meta:
        model = Interview
        fields = ["interview_date", "interview_time", "interview_mode", "venue_or_meeting_link", "interviewer"]
        widgets = {
            "interview_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "interview_time": forms.TimeInput(attrs={"class": "form-control", "type": "time"}),
            "interview_mode": forms.Select(attrs={"class": "form-select"}),
            "venue_or_meeting_link": forms.URLInput(attrs={"class": "form-control", "placeholder": "Venue or meeting link"}),
            "interviewer": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["interviewer"].queryset = __import__("accounts.models", fromlist=["Profile"]).Profile.objects.all()
