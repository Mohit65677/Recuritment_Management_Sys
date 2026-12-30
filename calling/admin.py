from django.contrib import admin
from .models import CallLog


@admin.register(CallLog)
class CallLogAdmin(admin.ModelAdmin):
    list_display = ("applicant", "consent_status", "call_outcome", "called_at", "simulated_call")
    list_filter = ("consent_status", "call_outcome", "simulated_call")
    search_fields = ("applicant__full_name", "applicant__email", "notes")
    list_editable = ("call_outcome",)
    date_hierarchy = "called_at"
    autocomplete_fields = ("applicant",)
