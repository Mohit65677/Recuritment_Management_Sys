import csv
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Avg, Q, F
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from applicants.models import Applicant, Application, ApplicantCategory
from calling.models import CallLog, CallOutcome, ConsentStatus
from interviews.models import Interview, InterviewStatus, ConfirmationStatus, InterviewMode
from jobs.models import JobPosting


@login_required
def reports_dashboard(request):
    """Main reports dashboard with all 10 reports and charts."""
    # ===== Report 1: Total Jobs =====
    total_jobs = JobPosting.objects.count()

    # ===== Report 2: Active and Closed Jobs =====
    active_jobs = JobPosting.objects.filter(posting_status="ACTIVE").count()
    closed_jobs = JobPosting.objects.filter(posting_status="CLOSED").count()
    draft_jobs = JobPosting.objects.filter(posting_status="DRAFT").count()
    archived_jobs = JobPosting.objects.filter(posting_status="ARCHIVED").count()

    # ===== Report 3: Total Applicants =====
    total_applicants = Applicant.objects.count()

    # ===== Report 4: Applicant Category-wise Counts =====
    category_counts = (
        Applicant.objects.values("applicant_category")
        .annotate(count=Count("id"))
        .order_by("applicant_category")
    )
    category_labels = []
    category_data = []
    category_map = dict(ApplicantCategory.choices)
    for item in category_counts:
        category_labels.append(category_map.get(item["applicant_category"], item["applicant_category"]))
        category_data.append(item["count"])

    # ===== Report 5: Applications per Job =====
    apps_per_job = (
        Application.objects.values("job__title")
        .annotate(count=Count("id"))
        .order_by("-count")[:10]
    )
    apps_per_job_labels = [item["job__title"] for item in apps_per_job]
    apps_per_job_data = [item["count"] for item in apps_per_job]
    apps_per_job_zipped = list(zip(apps_per_job_labels, apps_per_job_data))

    # ===== Report 6: Shortlisted Candidates =====
    shortlisted_candidates = (
        Application.objects.filter(shortlist_priority__gt=0)
        .select_related("applicant", "job")
        .order_by("-shortlist_priority")
    )
    shortlisted_count = shortlisted_candidates.count()

    # ===== Report 7: On Hold and Not Shortlisted Candidates =====
    on_hold_candidates = Application.objects.filter(application_status="ON_HOLD").count()
    not_shortlisted_candidates = Application.objects.filter(application_status="NOT_SHORTLISTED").count()

    # ===== Report 8: Calling Outcomes =====
    call_outcome_counts = (
        CallLog.objects.exclude(call_outcome__isnull=True)
        .exclude(call_outcome="")
        .values("call_outcome")
        .annotate(count=Count("id"))
        .order_by("call_outcome")
    )
    call_outcome_labels = []
    call_outcome_data = []
    call_outcome_map = dict(CallOutcome.choices)
    for item in call_outcome_counts:
        call_outcome_labels.append(call_outcome_map.get(item["call_outcome"], item["call_outcome"]))
        call_outcome_data.append(item["count"])

    total_calls = CallLog.objects.count()

    # ===== Report 9: Interview Statistics =====
    interview_status_counts = (
        Interview.objects.values("interview_status")
        .annotate(count=Count("id"))
        .order_by("interview_status")
    )
    interview_status_labels = []
    interview_status_data = []
    interview_status_map = dict(InterviewStatus.choices)
    for item in interview_status_counts:
        interview_status_labels.append(interview_status_map.get(item["interview_status"], item["interview_status"]))
        interview_status_data.append(item["count"])

    total_interviews = Interview.objects.count()
    completed_interviews = Interview.objects.filter(interview_status="COMPLETED").count()
    scheduled_interviews = Interview.objects.filter(interview_status="SCHEDULED").count()

    # Average rating
    avg_rating = (
        Interview.objects.filter(rating__isnull=False)
        .aggregate(avg_rating=Avg("rating"))["avg_rating"]
    )

    # ===== Report 10: Interview Confirmation Statistics =====
    confirmation_counts = (
        Interview.objects.values("confirmation_status")
        .annotate(count=Count("id"))
        .order_by("confirmation_status")
    )
    confirmation_labels = []
    confirmation_data = []
    confirmation_map = dict(ConfirmationStatus.choices)
    for item in confirmation_counts:
        confirmation_labels.append(
            confirmation_map.get(item["confirmation_status"], item["confirmation_status"])
        )
        confirmation_data.append(item["count"])

    # ===== Charts Data for Dashboard =====
    # Jobs by posting status (doughnut)
    job_status_counts = (
        JobPosting.objects.values("posting_status")
        .annotate(count=Count("id"))
        .order_by("posting_status")
    )
    job_status_labels = []
    job_status_chart_data = []
    job_status_map = dict(JobPosting.PostingStatus.choices)
    for item in job_status_counts:
        job_status_labels.append(job_status_map.get(item["posting_status"], item["posting_status"]))
        job_status_chart_data.append(item["count"])

    # Applications by status (doughnut)
    app_status_counts = (
        Application.objects.values("application_status")
        .annotate(count=Count("id"))
        .order_by("application_status")
    )
    app_status_labels_chart = []
    app_status_chart_data = []
    app_status_map = dict(Application.ApplicationStatus.choices)
    for item in app_status_counts:
        app_status_labels_chart.append(app_status_map.get(item["application_status"], item["application_status"]))
        app_status_chart_data.append(item["count"])

    # Applications over last 30 days (line)
    thirty_days_ago = timezone.now() - timedelta(days=30)
    daily_apps = (
        Application.objects.filter(applied_at__gte=thirty_days_ago)
        .extra(select={"day": "DATE(applied_at)"})
        .values("day")
        .annotate(count=Count("id"))
        .order_by("day")
    )
    daily_app_labels = [str(item["day"]) for item in daily_apps]
    daily_app_data = [item["count"] for item in daily_apps]

    # Dashboard summary
    total_applications = Application.objects.count()

    context = {
        # Report 1
        "total_jobs": total_jobs,
        # Report 2
        "active_jobs": active_jobs,
        "closed_jobs": closed_jobs,
        "draft_jobs": draft_jobs,
        "archived_jobs": archived_jobs,
        # Report 3
        "total_applicants": total_applicants,
        # Report 4
        "category_labels": category_labels,
        "category_data": category_data,
        # Report 5
        "apps_per_job_labels": apps_per_job_labels,
        "apps_per_job_data": apps_per_job_data,
        "apps_per_job_zipped": apps_per_job_zipped,
        # Report 6
        "shortlisted_candidates": shortlisted_candidates,
        "shortlisted_count": shortlisted_count,
        # Report 7
        "on_hold_candidates": on_hold_candidates,
        "not_shortlisted_candidates": not_shortlisted_candidates,
        # Report 8
        "call_outcome_labels": call_outcome_labels,
        "call_outcome_data": call_outcome_data,
        "total_calls": total_calls,
        # Report 9
        "interview_status_labels": interview_status_labels,
        "interview_status_data": interview_status_data,
        "total_interviews": total_interviews,
        "completed_interviews": completed_interviews,
        "scheduled_interviews": scheduled_interviews,
        "avg_rating": round(avg_rating, 2) if avg_rating else 0,
        # Report 10
        "confirmation_labels": confirmation_labels,
        "confirmation_data": confirmation_data,
        # Charts
        "job_status_labels": job_status_labels,
        "job_status_data": job_status_chart_data,
        "app_status_labels": app_status_labels_chart,
        "app_status_data": app_status_chart_data,
        "daily_app_labels": daily_app_labels,
        "daily_app_data": daily_app_data,
        # Dashboard summary
        "total_applications": total_applications,
        # Filter options
        "categories": ApplicantCategory.choices,
        "jobs": JobPosting.objects.all(),
        "interviewers": None,  # Will be set if needed
    }
    return render(request, "reports/reports_dashboard.html", context)


@login_required
def report_jobs(request):
    """Jobs report with filters."""
    jobs = JobPosting.objects.select_related("created_by__user").all()

    # Status filter
    status_filter = request.GET.get("status", "").strip()
    if status_filter:
        jobs = jobs.filter(posting_status=status_filter)

    # Department filter
    dept_filter = request.GET.get("department", "").strip()
    if dept_filter:
        jobs = jobs.filter(department__icontains=dept_filter)

    # Date range filter
    date_from = request.GET.get("date_from", "").strip()
    date_to = request.GET.get("date_to", "").strip()
    if date_from:
        jobs = jobs.filter(posting_date__gte=date_from)
    if date_to:
        jobs = jobs.filter(posting_date__lte=date_to)

    jobs = jobs.order_by("-posting_date")

    # Summary stats
    total = jobs.count()
    active = jobs.filter(posting_status="ACTIVE").count()
    closed = jobs.filter(posting_status="CLOSED").count()

    context = {
        "jobs": jobs,
        "total": total,
        "active": active,
        "closed": closed,
        "status_filter": status_filter,
        "dept_filter": dept_filter,
        "date_from": date_from,
        "date_to": date_to,
        "posting_statuses": JobPosting.PostingStatus.choices,
        "departments": JobPosting.objects.values_list("department", flat=True).distinct(),
    }
    return render(request, "reports/report_jobs.html", context)


@login_required
def report_applicants(request):
    """Applicants report with filters."""
    applicants = Applicant.objects.all()

    # Search
    search = request.GET.get("search", "").strip()
    if search:
        applicants = applicants.filter(
            Q(full_name__icontains=search)
            | Q(email__icontains=search)
            | Q(phone__icontains=search)
        )

    # Category filter
    category_filter = request.GET.get("category", "").strip()
    if category_filter:
        applicants = applicants.filter(applicant_category=category_filter)

    # Location filter
    location_filter = request.GET.get("location", "").strip()
    if location_filter:
        applicants = applicants.filter(location__icontains=location_filter)

    # Experience filter
    experience_filter = request.GET.get("experience", "").strip()
    if experience_filter:
        try:
            min_exp = int(experience_filter)
            applicants = applicants.filter(experience_years__gte=min_exp)
        except ValueError:
            pass

    applicants = applicants.order_by("-created_at")

    # Summary stats
    total = applicants.count()
    category_summary = (
        applicants.values("applicant_category")
        .annotate(count=Count("id"))
        .order_by("applicant_category")
    )
    category_map = dict(ApplicantCategory.choices)
    category_summary_list = []
    for item in category_summary:
        category_summary_list.append(
            {
                "label": category_map.get(item["applicant_category"], item["applicant_category"]),
                "count": item["count"],
            }
        )

    context = {
        "applicants": applicants,
        "total": total,
        "category_summary": category_summary_list,
        "search": search,
        "category_filter": category_filter,
        "location_filter": location_filter,
        "experience_filter": experience_filter,
        "categories": ApplicantCategory.choices,
        "locations": Applicant.objects.values_list("location", flat=True).distinct().exclude(location=""),
    }
    return render(request, "reports/report_applicants.html", context)


@login_required
def report_applications(request):
    """Applications report with filters."""
    applications = Application.objects.select_related("applicant", "job").all()

    # Status filter
    status_filter = request.GET.get("status", "").strip()
    if status_filter:
        applications = applications.filter(application_status=status_filter)

    # Screening filter
    screening_filter = request.GET.get("screening", "").strip()
    if screening_filter:
        applications = applications.filter(screening_status=screening_filter)

    # Job filter
    job_filter = request.GET.get("job", "").strip()
    if job_filter:
        applications = applications.filter(job_id=job_filter)

    applications = applications.order_by("-applied_at")

    # Summary stats
    total = applications.count()
    applied = applications.filter(application_status="APPLIED").count()
    reviewing = applications.filter(application_status="REVIEWING").count()
    shortlisted = applications.filter(shortlist_priority__gt=0).count()

    context = {
        "applications": applications,
        "total": total,
        "applied": applied,
        "reviewing": reviewing,
        "shortlisted": shortlisted,
        "status_filter": status_filter,
        "screening_filter": screening_filter,
        "job_filter": job_filter,
        "application_statuses": Application.ApplicationStatus.choices,
        "screening_statuses": Application.ScreeningStatus.choices,
        "jobs": JobPosting.objects.all(),
    }
    return render(request, "reports/report_applications.html", context)


@login_required
def report_calling(request):
    """Calling outcomes report with filters."""
    calls = CallLog.objects.select_related("applicant").all()

    # Outcome filter
    outcome_filter = request.GET.get("outcome", "").strip()
    if outcome_filter:
        calls = calls.filter(call_outcome=outcome_filter)

    # Consent filter
    consent_filter = request.GET.get("consent", "").strip()
    if consent_filter:
        calls = calls.filter(consent_status=consent_filter)

    # Date range filter
    date_from = request.GET.get("date_from", "").strip()
    date_to = request.GET.get("date_to", "").strip()
    if date_from:
        calls = calls.filter(called_at__gte=date_from)
    if date_to:
        calls = calls.filter(called_at__lte=date_to)

    calls = calls.order_by("-called_at")

    # Summary stats
    total = calls.count()
    outcome_summary = (
        calls.exclude(call_outcome__isnull=True)
        .exclude(call_outcome="")
        .values("call_outcome")
        .annotate(count=Count("id"))
        .order_by("call_outcome")
    )
    outcome_map = dict(CallOutcome.choices)
    outcome_summary_list = []
    for item in outcome_summary:
        outcome_summary_list.append(
            {
                "label": outcome_map.get(item["call_outcome"], item["call_outcome"]),
                "count": item["count"],
            }
        )

    consent_summary = (
        calls.values("consent_status")
        .annotate(count=Count("id"))
        .order_by("consent_status")
    )
    consent_map = dict(ConsentStatus.choices)
    consent_summary_list = []
    for item in consent_summary:
        consent_summary_list.append(
            {
                "label": consent_map.get(item["consent_status"], item["consent_status"]),
                "count": item["count"],
            }
        )

    context = {
        "calls": calls,
        "total": total,
        "outcome_summary": outcome_summary_list,
        "consent_summary": consent_summary_list,
        "outcome_filter": outcome_filter,
        "consent_filter": consent_filter,
        "date_from": date_from,
        "date_to": date_to,
        "call_outcomes": CallOutcome.choices,
        "consent_statuses": ConsentStatus.choices,
    }
    return render(request, "reports/report_calling.html", context)


@login_required
def report_interviews(request):
    """Interview statistics report with filters."""
    interviews = Interview.objects.select_related("application__applicant", "application__job", "interviewer").all()

    # Status filter
    status_filter = request.GET.get("status", "").strip()
    if status_filter:
        interviews = interviews.filter(interview_status=status_filter)

    # Mode filter
    mode_filter = request.GET.get("mode", "").strip()
    if mode_filter:
        interviews = interviews.filter(interview_mode=mode_filter)

    # Confirmation filter
    confirmation_filter = request.GET.get("confirmation", "").strip()
    if confirmation_filter:
        interviews = interviews.filter(confirmation_status=confirmation_filter)

    # Date range filter
    date_from = request.GET.get("date_from", "").strip()
    date_to = request.GET.get("date_to", "").strip()
    if date_from:
        interviews = interviews.filter(interview_date__gte=date_from)
    if date_to:
        interviews = interviews.filter(interview_date__lte=date_to)

    interviews = interviews.order_by("interview_date", "interview_time")

    # Summary stats
    total = interviews.count()
    scheduled = interviews.filter(interview_status="SCHEDULED").count()
    confirmed = interviews.filter(interview_status="CONFIRMED").count()
    completed = interviews.filter(interview_status="COMPLETED").count()
    cancelled = interviews.filter(interview_status="CANCELLED").count()

    # Average rating
    avg_rating = (
        interviews.filter(rating__isnull=False)
        .aggregate(avg_rating=Avg("rating"))["avg_rating"]
    )

    context = {
        "interviews": interviews,
        "total": total,
        "scheduled": scheduled,
        "confirmed": confirmed,
        "completed": completed,
        "cancelled": cancelled,
        "avg_rating": round(avg_rating, 2) if avg_rating else 0,
        "status_filter": status_filter,
        "mode_filter": mode_filter,
        "confirmation_filter": confirmation_filter,
        "date_from": date_from,
        "date_to": date_to,
        "interview_statuses": InterviewStatus.choices,
        "interview_modes": InterviewMode.choices,
        "confirmation_statuses": ConfirmationStatus.choices,
    }
    return render(request, "reports/report_interviews.html", context)


@login_required
def export_applicants_csv(request):
    """Export filtered applicants to CSV."""
    applicants = Applicant.objects.all()

    # Apply same filters as report_applicants
    search = request.GET.get("search", "").strip()
    if search:
        applicants = applicants.filter(
            Q(full_name__icontains=search)
            | Q(email__icontains=search)
            | Q(phone__icontains=search)
        )

    category_filter = request.GET.get("category", "").strip()
    if category_filter:
        applicants = applicants.filter(applicant_category=category_filter)

    location_filter = request.GET.get("location", "").strip()
    if location_filter:
        applicants = applicants.filter(location__icontains=location_filter)

    experience_filter = request.GET.get("experience", "").strip()
    if experience_filter:
        try:
            min_exp = int(experience_filter)
            applicants = applicants.filter(experience_years__gte=min_exp)
        except ValueError:
            pass

    applicants = applicants.order_by("-created_at")

    # Create CSV response
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="applicants_report.csv"'

    writer = csv.writer(response)
    writer.writerow(
        [
            "Full Name",
            "Email",
            "Phone",
            "Location",
            "Education",
            "Skills",
            "Experience (Years)",
            "Category",
            "Resume",
            "Created At",
        ]
    )

    category_map = dict(ApplicantCategory.choices)
    for a in applicants:
        writer.writerow(
            [
                a.full_name,
                a.email,
                a.phone,
                a.location or "",
                a.education or "",
                a.skills or "",
                a.experience_years,
                category_map.get(a.applicant_category, a.applicant_category),
                a.resume.url if a.resume else "",
                a.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            ]
        )

    return response


@login_required
def export_interviews_csv(request):
    """Export interview schedule to CSV."""
    interviews = Interview.objects.select_related("application__applicant", "application__job", "interviewer").all()

    # Apply filters
    status_filter = request.GET.get("status", "").strip()
    if status_filter:
        interviews = interviews.filter(interview_status=status_filter)

    date_from = request.GET.get("date_from", "").strip()
    date_to = request.GET.get("date_to", "").strip()
    if date_from:
        interviews = interviews.filter(interview_date__gte=date_from)
    if date_to:
        interviews = interviews.filter(interview_date__lte=date_to)

    interviews = interviews.order_by("interview_date", "interview_time")

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="interview_schedule_report.csv"'

    writer = csv.writer(response)
    writer.writerow(
        [
            "Candidate",
            "Job",
            "Interview Date",
            "Interview Time",
            "Mode",
            "Venue/Meeting Link",
            "Interviewer",
            "Status",
            "Confirmation",
            "Rating",
            "Feedback",
            "Created At",
        ]
    )

    interviewer_map = {}
    for i in interviews:
        writer.writerow(
            [
                i.application.applicant.full_name,
                i.application.job.title,
                i.interview_date.strftime("%Y-%m-%d"),
                i.interview_time.strftime("%H:%M:%S"),
                i.get_interview_mode_display(),
                i.venue_or_meeting_link or "",
                i.interviewer.user.get_full_name or i.interviewer.user.username if i.interviewer else "",
                i.get_interview_status_display(),
                i.get_confirmation_status_display(),
                i.rating or "",
                i.feedback or "",
                i.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            ]
        )

    return response


@login_required
def export_calling_csv(request):
    """Export calling outcomes to CSV."""
    calls = CallLog.objects.select_related("applicant").all()

    # Apply filters
    outcome_filter = request.GET.get("outcome", "").strip()
    if outcome_filter:
        calls = calls.filter(call_outcome=outcome_filter)

    consent_filter = request.GET.get("consent", "").strip()
    if consent_filter:
        calls = calls.filter(consent_status=consent_filter)

    date_from = request.GET.get("date_from", "").strip()
    date_to = request.GET.get("date_to", "").strip()
    if date_from:
        calls = calls.filter(called_at__gte=date_from)
    if date_to:
        calls = calls.filter(called_at__lte=date_to)

    calls = calls.order_by("-called_at")

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="calling_outcomes_report.csv"'

    writer = csv.writer(response)
    writer.writerow(
        [
            "Applicant",
            "Phone",
            "Consent Status",
            "Consent Recorded At",
            "Opt Out At",
            "Call Outcome",
            "Duration (Seconds)",
            "Called At",
            "Simulated",
            "Notes",
        ]
    )

    consent_map = dict(ConsentStatus.choices)
    outcome_map = dict(CallOutcome.choices)
    for c in calls:
        writer.writerow(
            [
                c.applicant.full_name,
                c.applicant.phone,
                consent_map.get(c.consent_status, c.consent_status),
                c.consent_recorded_at.strftime("%Y-%m-%d %H:%M:%S") if c.consent_recorded_at else "",
                c.opt_out_at.strftime("%Y-%m-%d %H:%M:%S") if c.opt_out_at else "",
                outcome_map.get(c.call_outcome, c.call_outcome) if c.call_outcome else "",
                c.call_duration_seconds or "",
                c.called_at.strftime("%Y-%m-%d %H:%M:%S"),
                "Yes" if c.simulated_call else "No",
                c.notes or "",
            ]
        )

    return response


@login_required
def recruitment_summary(request):
    """Final recruitment summary report."""
    # Overall stats
    total_jobs = JobPosting.objects.count()
    active_jobs = JobPosting.objects.filter(posting_status="ACTIVE").count()
    total_applicants = Applicant.objects.count()
    total_applications = Application.objects.count()
    total_interviews = Interview.objects.count()
    total_calls = CallLog.objects.count()

    # Conversion funnel
    applied = Application.objects.filter(application_status="APPLIED").count()
    reviewing = Application.objects.filter(application_status="REVIEWING").count()
    shortlisted = Application.objects.filter(shortlist_priority__gt=0).count()
    on_hold = Application.objects.filter(application_status="ON_HOLD").count()
    not_shortlisted = Application.objects.filter(application_status="NOT_SHORTLISTED").count()
    withdrawn = Application.objects.filter(application_status="WITHDRAWN").count()

    # Interview conversions
    interviews_scheduled = Interview.objects.filter(interview_status="SCHEDULED").count()
    interviews_confirmed = Interview.objects.filter(interview_status="CONFIRMED").count()
    interviews_completed = Interview.objects.filter(interview_status="COMPLETED").count()
    interviews_cancelled = Interview.objects.filter(interview_status="CANCELLED").count()

    # Calling outcomes
    calls_interested = CallLog.objects.filter(call_outcome="INTERESTED").count()
    calls_not_interested = CallLog.objects.filter(call_outcome="NOT_INTERESTED").count()
    calls_no_answer = CallLog.objects.filter(call_outcome="NO_ANSWER").count()
    calls_busy = CallLog.objects.filter(call_outcome="BUSY").count()
    calls_invalid = CallLog.objects.filter(call_outcome="INVALID_NUMBER").count()

    # Consent stats
    consent_given = CallLog.objects.filter(consent_status="GIVEN").count()
    consent_withdrawn = CallLog.objects.filter(consent_status="WITHDRAWN").count()

    context = {
        "total_jobs": total_jobs,
        "active_jobs": active_jobs,
        "total_applicants": total_applicants,
        "total_applications": total_applications,
        "total_interviews": total_interviews,
        "total_calls": total_calls,
        # Funnel
        "applied": applied,
        "reviewing": reviewing,
        "shortlisted": shortlisted,
        "on_hold": on_hold,
        "not_shortlisted": not_shortlisted,
        "withdrawn": withdrawn,
        # Interviews
        "interviews_scheduled": interviews_scheduled,
        "interviews_confirmed": interviews_confirmed,
        "interviews_completed": interviews_completed,
        "interviews_cancelled": interviews_cancelled,
        # Calling
        "calls_interested": calls_interested,
        "calls_not_interested": calls_not_interested,
        "calls_no_answer": calls_no_answer,
        "calls_busy": calls_busy,
        "calls_invalid": calls_invalid,
        "consent_given": consent_given,
        "consent_withdrawn": consent_withdrawn,
    }
    return render(request, "reports/recruitment_summary.html", context)
