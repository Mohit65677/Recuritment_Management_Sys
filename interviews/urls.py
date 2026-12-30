from django.urls import path

from . import views

app_name = "interviews"

urlpatterns = [
    path("", views.interview_list, name="interview_list"),
    path("schedule/", views.interview_create, name="interview_create"),
    path("<int:pk>/", views.interview_detail, name="interview_detail"),
    path("<int:pk>/update/", views.interview_update, name="interview_update"),
    path("<int:pk>/cancel/", views.interview_cancel, name="interview_cancel"),
    path("<int:pk>/reschedule/", views.interview_reschedule, name="interview_reschedule"),
    path("<int:pk>/confirm/", views.interview_confirm, name="interview_confirm"),
    path("<int:pk>/feedback/", views.interview_feedback, name="interview_feedback"),
    path("applicant/<int:applicant_pk>/history/", views.interview_history, name="interview_history"),
    path("schedule-view/", views.hiring_team_schedule, name="hiring_team_schedule"),
]
