from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import CallLog


@login_required
def call_log_list(request):
    call_logs = CallLog.objects.select_related("applicant").order_by("-called_at")
    return render(request, "calling/call_log_list.html", {"call_logs": call_logs})
