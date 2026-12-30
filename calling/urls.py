from django.urls import path

from . import views

app_name = "calling"

urlpatterns = [
    path("", views.call_log_list, name="call_log_list"),
]
