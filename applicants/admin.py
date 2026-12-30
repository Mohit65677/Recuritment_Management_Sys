from django.contrib import admin
from .models import Applicant, Application


@admin.register(Applicant)
class ApplicantAdmin(admin.ModelAdmin):
    list_display = ("full_name", "email", "phone", "applicant_category", "experience_years", "created_at")
    list_filter = ("applicant_category", "experience_years", "created_at")
    search_fields = ("full_name", "email", "phone", "skills")
    list_editable = ("applicant_category",)
    date_hierarchy = "created_at"


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("applicant", "job", "applied_at", "application_status", "screening_status", "shortlist_priority", "shortlisted_at")
    list_filter = ("application_status", "screening_status", "shortlist_priority")
    search_fields = ("applicant__full_name", "applicant__email", "job__title")
    list_editable = ("application_status", "screening_status", "shortlist_priority")
    date_hierarchy = "applied_at"
    autocomplete_fields = ("applicant", "job")
