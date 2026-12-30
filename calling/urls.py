from django.urls import path

from . import views

app_name = "calling"

urlpatterns = [
    path("", views.call_log_list, name="call_log_list"),
    path("dashboard/", views.calling_dashboard, name="calling_dashboard"),
    path("<int:applicant_pk>/consent/", views.record_consent, name="record_consent"),
    path("<int:applicant_pk>/opt-out/", views.record_opt_out, name="record_opt_out"),
    path("<int:applicant_pk>/simulate-call/", views.simulate_call, name="simulate_call"),
    path("<int:applicant_pk>/logs/", views.applicant_call_logs, name="applicant_call_logs"),
]
