from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    path("dashboard/", views.reports_dashboard, name="dashboard"),
    path("jobs/", views.report_jobs, name="report_jobs"),
    path("applicants/", views.report_applicants, name="report_applicants"),
    path("applications/", views.report_applications, name="report_applications"),
    path("calling/", views.report_calling, name="report_calling"),
    path("interviews/", views.report_interviews, name="report_interviews"),
    path("export/applicants/", views.export_applicants_csv, name="export_applicants"),
    path("export/interviews/", views.export_interviews_csv, name="export_interviews"),
    path("export/calling/", views.export_calling_csv, name="export_calling"),
    path("summary/", views.recruitment_summary, name="recruitment_summary"),
]
