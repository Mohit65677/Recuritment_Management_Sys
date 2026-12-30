from django.contrib import admin
from .models import JobPosting


@admin.register(JobPosting)
class JobPostingAdmin(admin.ModelAdmin):
    list_display = ("title", "department", "location", "employment_type", "source", "posting_status", "posting_date")
    list_filter = ("posting_status", "employment_type", "source", "department")
    search_fields = ("title", "department", "location", "external_reference")
    list_editable = ("posting_status",)
    date_hierarchy = "posting_date"
