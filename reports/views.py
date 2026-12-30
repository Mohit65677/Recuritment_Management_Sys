from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import render
from django.utils import timezone

from applicants.models import Applicant, Application
from calling.models import CallLog
from interviews.models import Interview
from jobs.models import JobPosting


@login_required
def dashboard(request):
    total_jobs = JobPosting.objects.count()
    active_jobs = JobPosting.objects.filter(posting_status="ACTIVE").count()
    total_applicants = Applicant.objects.count()
    total_applications = Application.objects.count()
    total_interviews = Interview.objects.count()
    total_calls = CallLog.objects.count()

    recent_jobs = (
        JobPosting.objects.select_related("created_by__user")
        .order_by("-posting_date")[:5]
    )
    recent_applicants = Applicant.objects.order_by("-created_at")[:5]

    # Applications by status for chart
    app_status_counts = (
        Application.objects.values("application_status")
        .annotate(count=Count("id"))
        .order_by("application_status")
    )
    app_status_labels = [item["application_status"] for item in app_status_counts]
    app_status_data = [item["count"] for item in app_status_counts]

    # Jobs by posting status for chart
    job_status_counts = (
        JobPosting.objects.values("posting_status")
        .annotate(count=Count("id"))
        .order_by("posting_status")
    )
    job_status_labels = [item["posting_status"] for item in job_status_counts]
    job_status_data = [item["count"] for item in job_status_counts]

    # Applications over last 7 days
    seven_days_ago = timezone.now() - timezone.timedelta(days=7)
    daily_apps = (
        Application.objects.filter(applied_at__gte=seven_days_ago)
        .extra(select={"day": "DATE(applied_at)"})
        .values("day")
        .annotate(count=Count("id"))
        .order_by("day")
    )
    daily_app_labels = [item["day"] for item in daily_apps]
    daily_app_data = [item["count"] for item in daily_apps]

    context = {
        "total_jobs": total_jobs,
        "active_jobs": active_jobs,
        "total_applicants": total_applicants,
        "total_applications": total_applications,
        "total_interviews": total_interviews,
        "total_calls": total_calls,
        "recent_jobs": recent_jobs,
        "recent_applicants": recent_applicants,
        "app_status_labels": app_status_labels,
        "app_status_data": app_status_data,
        "job_status_labels": job_status_labels,
        "job_status_data": job_status_data,
        "daily_app_labels": daily_app_labels,
        "daily_app_data": daily_app_data,
    }
    return render(request, "reports/dashboard.html", context)
