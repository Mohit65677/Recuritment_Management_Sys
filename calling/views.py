from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q

from .models import CallLog, ConsentStatus, CallOutcome
from .forms import ConsentRecordForm, OptOutForm, SimulateCallForm
from applicants.models import Applicant, Application


@login_required
def calling_dashboard(request):
    """Dashboard to select shortlisted candidates for calling."""
    # Get applicants who have at least one shortlisted application (priority > 0)
    shortlisted_applicants = (
        Applicant.objects.filter(applications__shortlist_priority__gt=0)
        .distinct()
        .order_by("full_name")
    )

    # Build applicant status info
    applicant_data = []
    for applicant in shortlisted_applicants:
        latest_call = CallLog.objects.filter(applicant=applicant).order_by("-called_at").first()
        can_call, reason = applicant.can_be_called() if hasattr(applicant, "can_be_called") else (True, "")

        # Use CallLog class method logic inline
        latest_log = CallLog.objects.filter(applicant=applicant).order_by("-called_at").first()
        can_call = True
        reason = ""
        if latest_log:
            if latest_log.consent_status == ConsentStatus.WITHDRAWN:
                can_call = False
                reason = "Consent withdrawn"
            elif latest_log.opt_out_at:
                can_call = False
                reason = "Opted out"
            elif latest_log.consent_status != ConsentStatus.GIVEN:
                can_call = False
                reason = "Consent not given"

        if can_call:
            today = timezone.now().date()
            today_calls = CallLog.objects.filter(
                applicant=applicant,
                called_at__date=today,
                call_outcome__isnull=False,
            ).count()
            if today_calls >= CallLog.MAX_CALLS_PER_DAY:
                can_call = False
                reason = f"Daily limit ({CallLog.MAX_CALLS_PER_DAY}) reached"

            if can_call:
                min_time = timezone.now() - timezone.timedelta(hours=CallLog.MIN_HOURS_BETWEEN_CALLS)
                recent = CallLog.objects.filter(
                    applicant=applicant,
                    called_at__gte=min_time,
                    call_outcome__isnull=False,
                ).exists()
                if recent:
                    can_call = False
                    reason = f"Wait {CallLog.MIN_HOURS_BETWEEN_CALLS}h between calls"

        applicant_data.append({
            "applicant": applicant,
            "latest_call": latest_call,
            "can_call": can_call,
            "reason": reason,
            "consent_status": latest_log.consent_status if latest_log else ConsentStatus.NOT_GIVEN,
        })

    context = {
        "applicant_data": applicant_data,
    }
    return render(request, "calling/calling_dashboard.html", context)


@login_required
def record_consent(request, applicant_pk):
    """Record consent for an applicant."""
    applicant = get_object_or_404(Applicant, pk=applicant_pk)

    # Get or create the latest CallLog for this applicant to attach consent
    latest_call = CallLog.objects.filter(applicant=applicant).order_by("-called_at").first()

    if request.method == "POST":
        form = ConsentRecordForm(request.POST)
        if form.is_valid():
            consent_status = form.cleaned_data["consent_status"]
            consent_recorded_at = form.cleaned_data.get("consent_recorded_at") or timezone.now()
            notes = form.cleaned_data.get("notes", "")

            # Create a new call log entry for consent recording
            CallLog.objects.create(
                applicant=applicant,
                consent_status=consent_status,
                consent_recorded_at=consent_recorded_at,
                notes=notes,
                simulated_call=True,
            )
            messages.success(request, f"Consent recorded for {applicant.full_name}.")
            return redirect("calling:calling_dashboard")
    else:
        initial = {}
        if latest_call:
            initial["consent_status"] = latest_call.consent_status
            initial["notes"] = latest_call.notes
        form = ConsentRecordForm(initial=initial)

    context = {
        "form": form,
        "applicant": applicant,
        "action": "Record Consent",
    }
    return render(request, "calling/consent_form.html", context)


@login_required
def record_opt_out(request, applicant_pk):
    """Record opt-out for an applicant."""
    applicant = get_object_or_404(Applicant, pk=applicant_pk)

    if request.method == "POST":
        form = OptOutForm(request.POST)
        if form.is_valid():
            opt_out_at = form.cleaned_data.get("opt_out_at") or timezone.now()
            notes = form.cleaned_data.get("notes", "")

            CallLog.objects.create(
                applicant=applicant,
                consent_status=ConsentStatus.WITHDRAWN,
                opt_out_at=opt_out_at,
                notes=notes,
                simulated_call=True,
            )
            messages.success(request, f"Opt-out recorded for {applicant.full_name}.")
            return redirect("calling:calling_dashboard")
    else:
        form = OptOutForm()

    context = {
        "form": form,
        "applicant": applicant,
        "action": "Record Opt-Out",
    }
    return render(request, "calling/consent_form.html", context)


@login_required
def simulate_call(request, applicant_pk):
    """Simulate a call to an applicant and record the outcome."""
    applicant = get_object_or_404(Applicant, pk=applicant_pk)

    # Check consent: must have a GIVEN consent record, not withdrawn, no opt-out
    latest_log = CallLog.objects.filter(applicant=applicant).order_by("-called_at").first()
    can_call = True
    reason = ""

    if latest_log is None:
        can_call = False
        reason = "Consent has not been given. Please record consent first."
    elif latest_log.consent_status == ConsentStatus.WITHDRAWN:
        can_call = False
        reason = "Consent has been withdrawn."
    elif latest_log.opt_out_at:
        can_call = False
        reason = "Applicant has opted out."
    elif latest_log.consent_status != ConsentStatus.GIVEN:
        can_call = False
        reason = "Consent has not been given. Please record consent first."

    if can_call:
        # Frequency: max calls per day (only count actual calls with outcomes)
        today = timezone.now().date()
        today_calls = CallLog.objects.filter(
            applicant=applicant,
            called_at__date=today,
            call_outcome__isnull=False,
        ).count()
        if today_calls >= CallLog.MAX_CALLS_PER_DAY:
            can_call = False
            reason = f"Maximum {CallLog.MAX_CALLS_PER_DAY} calls per day reached."

    if can_call:
        # Frequency: min hours between calls (only count actual calls with outcomes)
        min_time = timezone.now() - timezone.timedelta(hours=CallLog.MIN_HOURS_BETWEEN_CALLS)
        recent_call = CallLog.objects.filter(
            applicant=applicant,
            called_at__gte=min_time,
            call_outcome__isnull=False,
        ).exists()
        if recent_call:
            can_call = False
            reason = f"Must wait at least {CallLog.MIN_HOURS_BETWEEN_CALLS} hours between calls."

    if not can_call:
        messages.error(request, f"Cannot call {applicant.full_name}: {reason}")
        return redirect("calling:calling_dashboard")

    if request.method == "POST":
        form = SimulateCallForm(request.POST)
        # Set consent and applicant on the backing instance so model validation passes
        form.instance.consent_status = ConsentStatus.GIVEN
        form.instance.applicant_id = applicant.pk
        if form.is_valid():
            call = form.save(commit=False)
            call.consent_recorded_at = latest_log.consent_recorded_at if latest_log else timezone.now()
            call.simulated_call = True
            call.save()
            messages.success(
                request,
                f"Simulated call to {applicant.full_name} recorded: {call.get_call_outcome_display()}.",
            )
            return redirect("calling:call_log_list")
    else:
        form = SimulateCallForm()

    context = {
        "form": form,
        "applicant": applicant,
    }
    return render(request, "calling/simulate_call.html", context)


@login_required
def call_log_list(request):
    """List all call logs."""
    call_logs = CallLog.objects.select_related("applicant").order_by("-called_at")
    return render(request, "calling/call_log_list.html", {"call_logs": call_logs})


@login_required
def applicant_call_logs(request, applicant_pk):
    """List call logs for a specific applicant."""
    applicant = get_object_or_404(Applicant, pk=applicant_pk)
    call_logs = CallLog.objects.filter(applicant=applicant).order_by("-called_at")
    return render(
        request,
        "calling/applicant_call_logs.html",
        {"applicant": applicant, "call_logs": call_logs},
    )
