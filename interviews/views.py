from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db.models import Q, Count
from datetime import timedelta

from .models import Interview, InterviewMode, InterviewStatus, ConfirmationStatus
from .forms import InterviewForm, InterviewRescheduleForm
from applicants.models import Applicant, Application
from jobs.models import JobPosting
from accounts.models import Profile


@login_required
def interview_list(request):
    """List all interviews with optional filtering."""
    interviews = Interview.objects.select_related("application__applicant", "application__job", "interviewer").all()

    # Filter by status
    status_filter = request.GET.get("status", "").strip()
    if status_filter:
        interviews = interviews.filter(interview_status=status_filter)

    # Filter by mode
    mode_filter = request.GET.get("mode", "").strip()
    if mode_filter:
        interviews = interviews.filter(interview_mode=mode_filter)

    # Filter by interviewer
    interviewer_filter = request.GET.get("interviewer", "").strip()
    if interviewer_filter:
        interviews = interviews.filter(interviewer_id=interviewer_filter)

    interviews = interviews.order_by("interview_date", "interview_time")

    context = {
        "interviews": interviews,
        "status_filter": status_filter,
        "mode_filter": mode_filter,
        "interviewer_filter": interviewer_filter,
        "interview_statuses": InterviewStatus.choices,
        "interview_modes": InterviewMode.choices,
        "interviewers": Profile.objects.all(),
    }
    return render(request, "interviews/interview_list.html", context)


@login_required
def interview_detail(request, pk):
    """View interview details."""
    interview = get_object_or_404(
        Interview.objects.select_related("application__applicant", "application__job", "interviewer"),
        pk=pk,
    )
    return render(request, "interviews/interview_detail.html", {"interview": interview})


@login_required
def interview_create(request):
    """Create a new interview."""
    if request.method == "POST":
        form = InterviewForm(request.POST)
        if form.is_valid():
            interview = form.save()
            messages.success(request, "Interview scheduled successfully.")
            return redirect("interviews:interview_detail", pk=interview.pk)
    else:
        form = InterviewForm()
    return render(request, "interviews/interview_form.html", {"form": form, "action": "Schedule"})


@login_required
def interview_update(request, pk):
    """Update an existing interview."""
    interview = get_object_or_404(Interview, pk=pk)
    if request.method == "POST":
        form = InterviewForm(request.POST, instance=interview)
        if form.is_valid():
            form.save()
            messages.success(request, "Interview updated successfully.")
            return redirect("interviews:interview_detail", pk=interview.pk)
    else:
        form = InterviewForm(instance=interview)
    return render(
        request,
        "interviews/interview_form.html",
        {"form": form, "action": "Update", "interview": interview},
    )


@login_required
def interview_cancel(request, pk):
    """Cancel an interview."""
    interview = get_object_or_404(Interview, pk=pk)
    if request.method == "POST":
        reason = request.POST.get("reason", "")
        try:
            interview.cancel(reason=reason)
            messages.success(request, "Interview cancelled successfully.")
        except ValidationError as e:
            messages.error(request, str(e))
        return redirect("interviews:interview_detail", pk=interview.pk)
    return render(request, "interviews/interview_cancel.html", {"interview": interview})


@login_required
def interview_reschedule(request, pk):
    """Reschedule an interview."""
    interview = get_object_or_404(Interview, pk=pk)
    if not interview.can_be_rescheduled():
        messages.error(request, "This interview cannot be rescheduled.")
        return redirect("interviews:interview_detail", pk=interview.pk)

    if request.method == "POST":
        form = InterviewRescheduleForm(request.POST, instance=interview)
        if form.is_valid():
            new_interview = interview.reschedule(
                new_date=form.cleaned_data["interview_date"],
                new_time=form.cleaned_data["interview_time"],
                new_mode=form.cleaned_data["interview_mode"],
                new_venue=form.cleaned_data["venue_or_meeting_link"],
                new_interviewer=form.cleaned_data["interviewer"],
            )
            messages.success(request, "Interview rescheduled successfully.")
            return redirect("interviews:interview_detail", pk=new_interview.pk)
    else:
        form = InterviewRescheduleForm(instance=interview)
    return render(
        request,
        "interviews/interview_reschedule.html",
        {"form": form, "interview": interview},
    )


@login_required
def interview_confirm(request, pk):
    """Confirm/decline/no-response tracking for an interview."""
    interview = get_object_or_404(Interview, pk=pk)
    if request.method == "POST":
        action = request.POST.get("action", "")
        if action == "confirm":
            interview.confirm()
            messages.success(request, "Interview confirmed.")
        elif action == "decline":
            interview.decline()
            messages.success(request, "Interview declined.")
        elif action == "no_response":
            interview.mark_no_response()
            messages.success(request, "Interview marked as no response.")
        return redirect("interviews:interview_detail", pk=interview.pk)
    return render(request, "interviews/interview_confirm.html", {"interview": interview})


@login_required
def interview_feedback(request, pk):
    """Add feedback and rating to an interview."""
    interview = get_object_or_404(Interview, pk=pk)
    if request.method == "POST":
        interview.feedback = request.POST.get("feedback", "")
        rating = request.POST.get("rating")
        interview.rating = int(rating) if rating else None
        interview.save(update_fields=["feedback", "rating", "updated_at"])
        messages.success(request, "Interview feedback saved.")
        return redirect("interviews:interview_detail", pk=interview.pk)
    return render(request, "interviews/interview_feedback.html", {"interview": interview})


@login_required
def interview_history(request, applicant_pk):
    """View interview history for an applicant."""
    applicant = get_object_or_404(Applicant, pk=applicant_pk)
    interviews = (
        Interview.objects.filter(application__applicant=applicant)
        .select_related("application__job", "interviewer")
        .order_by("-interview_date", "-interview_time")
    )
    return render(
        request,
        "interviews/interview_history.html",
        {"applicant": applicant, "interviews": interviews},
    )


@login_required
def hiring_team_schedule(request):
    """Hiring team schedule view with interviewer conflict detection."""
    # Get date range (default to next 7 days)
    start_date = request.GET.get("start_date", "")
    end_date = request.GET.get("end_date", "")

    if start_date:
        start_date = timezone.datetime.strptime(start_date, "%Y-%m-%d").date()
    else:
        start_date = timezone.now().date()

    if end_date:
        end_date = timezone.datetime.strptime(end_date, "%Y-%m-%d").date()
    else:
        end_date = start_date + timedelta(days=7)

    interviews = (
        Interview.objects.filter(interview_date__gte=start_date, interview_date__lte=end_date)
        .select_related("application__applicant", "application__job", "interviewer")
        .order_by("interview_date", "interview_time", "interviewer")
    )

    # Detect conflicts: same interviewer, same date and time
    conflicts = []
    seen = {}
    for interview in interviews:
        if interview.interview_status in [InterviewStatus.CANCELLED, InterviewStatus.NO_SHOW]:
            continue
        key = (interview.interviewer_id, interview.interview_date, interview.interview_time)
        if key in seen:
            conflicts.append((seen[key], interview))
        else:
            seen[key] = interview

    # Group by date for display
    from collections import defaultdict
    schedule_by_date = defaultdict(list)
    for interview in interviews:
        schedule_by_date[interview.interview_date].append(interview)

    context = {
        "start_date": start_date,
        "end_date": end_date,
        "schedule_by_date": dict(schedule_by_date),
        "conflicts": conflicts,
        "interviewers": Profile.objects.all(),
    }
    return render(request, "interviews/hiring_team_schedule.html", context)
