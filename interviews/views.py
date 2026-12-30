from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import Interview


@login_required
def interview_list(request):
    interviews = Interview.objects.select_related("application__applicant", "interviewer").order_by("interview_date", "interview_time")
    return render(request, "interviews/interview_list.html", {"interviews": interviews})
