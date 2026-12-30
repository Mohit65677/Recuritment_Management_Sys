from django.contrib import admin
from .models import Interview


@admin.register(Interview)
class InterviewAdmin(admin.ModelAdmin):
    list_display = ("application", "interview_date", "interview_time", "interview_mode", "interview_status", "confirmation_status", "interviewer")
    list_filter = ("interview_status", "confirmation_status", "interview_mode", "interview_date")
    search_fields = ("application__applicant__full_name", "application__job__title", "venue_or_meeting_link", "feedback")
    list_editable = ("interview_status", "confirmation_status")
    date_hierarchy = "interview_date"
    autocomplete_fields = ("application", "interviewer")
