from django.urls import path

from . import views

app_name = "applicants"

urlpatterns = [
    path("", views.applicant_list, name="applicant_list"),
    path("register/", views.applicant_create, name="applicant_register"),
    path("<int:pk>/", views.applicant_detail, name="applicant_detail"),
    path("<int:pk>/update/", views.applicant_update, name="applicant_update"),
    path("applications/create/", views.application_create, name="application_create"),
    path(
        "applications/<int:pk>/screening/",
        views.application_screening,
        name="application_screening",
    ),
]
