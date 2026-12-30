from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.contrib import messages
from django.utils import timezone

from .models import Applicant, Application, ApplicantCategory
from .forms import ApplicantForm, ApplicationForm, ApplicationScreeningForm
from jobs.models import JobPosting


@login_required
def applicant_list(request):
    applicants = Applicant.objects.all()

    # Search by name, email, phone
    search_query = request.GET.get("search", "").strip()
    if search_query:
        applicants = applicants.filter(
            Q(full_name__icontains=search_query)
            | Q(email__icontains=search_query)
            | Q(phone__icontains=search_query)
        )

    # Filter by category
    category_filter = request.GET.get("category", "").strip()
    if category_filter:
        applicants = applicants.filter(applicant_category=category_filter)

    # Filter by location
    location_filter = request.GET.get("location", "").strip()
    if location_filter:
        applicants = applicants.filter(location__icontains=location_filter)

    # Filter by skills
    skills_filter = request.GET.get("skills", "").strip()
    if skills_filter:
        applicants = applicants.filter(skills__icontains=skills_filter)

    # Filter by experience (minimum years)
    experience_filter = request.GET.get("experience", "").strip()
    if experience_filter:
        try:
            min_exp = int(experience_filter)
            applicants = applicants.filter(experience_years__gte=min_exp)
        except ValueError:
            pass

    applicants = applicants.order_by("-created_at")

    # Category-wise applicant counts
    category_counts = (
        Applicant.objects.values("applicant_category")
        .annotate(count=Count("id"))
        .order_by("applicant_category")
    )
    category_count_map = dict(ApplicantCategory.choices)
    category_count_list = []
    for code, label in ApplicantCategory.choices:
        count = 0
        for item in category_counts:
            if item["applicant_category"] == code:
                count = item["count"]
                break
        category_count_list.append({"label": label, "count": count, "code": code})

    paginator = Paginator(applicants, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "page_obj": page_obj,
        "applicants": page_obj.object_list,
        "search_query": search_query,
        "category_filter": category_filter,
        "location_filter": location_filter,
        "skills_filter": skills_filter,
        "experience_filter": experience_filter,
        "categories": ApplicantCategory.choices,
        "category_count_list": category_count_list,
    }
    return render(request, "applicants/applicant_list.html", context)


@login_required
def applicant_detail(request, pk):
    applicant = get_object_or_404(Applicant, pk=pk)
    applications = Application.objects.filter(applicant=applicant).select_related("job")
    context = {
        "applicant": applicant,
        "applications": applications,
    }
    return render(request, "applicants/applicant_detail.html", context)


@login_required
def applicant_create(request):
    if request.method == "POST":
        form = ApplicantForm(request.POST, request.FILES)
        if form.is_valid():
            applicant = form.save()
            messages.success(request, "Applicant registered successfully.")
            return redirect("applicants:applicant_detail", pk=applicant.pk)
    else:
        form = ApplicantForm()
    return render(request, "applicants/applicant_form.html", {"form": form, "action": "Register"})


@login_required
def applicant_update(request, pk):
    applicant = get_object_or_404(Applicant, pk=pk)
    if request.method == "POST":
        form = ApplicantForm(request.POST, request.FILES, instance=applicant)
        if form.is_valid():
            form.save()
            messages.success(request, "Applicant profile updated successfully.")
            return redirect("applicants:applicant_detail", pk=applicant.pk)
    else:
        form = ApplicantForm(instance=applicant)
    return render(
        request,
        "applicants/applicant_form.html",
        {"form": form, "action": "Update", "applicant": applicant},
    )


@login_required
def application_create(request):
    applicant_pk = request.GET.get("applicant")
    if request.method == "POST":
        form = ApplicationForm(request.POST)
        if form.is_valid():
            application = form.save()
            if application.shortlist_priority > 0:
                application.shortlisted_at = timezone.now()
                application.save(update_fields=["shortlisted_at"])
            messages.success(request, "Application registered successfully.")
            return redirect("applicants:applicant_detail", pk=application.applicant.pk)
    else:
        form = ApplicationForm()
        if applicant_pk:
            try:
                form.fields["applicant"].initial = Applicant.objects.get(pk=applicant_pk)
            except Applicant.DoesNotExist:
                pass
    return render(
        request,
        "applicants/application_form.html",
        {"form": form, "action": "Register", "applicant_pk": applicant_pk},
    )


@login_required
def application_screening(request, pk):
    application = get_object_or_404(Application, pk=pk)
    if request.method == "POST":
        form = ApplicationScreeningForm(request.POST, instance=application)
        if form.is_valid():
            app = form.save(commit=False)
            # Auto-set shortlisted_at when priority > 0
            if app.shortlist_priority and app.shortlist_priority > 0:
                if not app.shortlisted_at:
                    app.shortlisted_at = timezone.now()
            elif app.shortlist_priority == 0:
                app.shortlisted_at = None
            app.save()
            messages.success(request, "Application screening updated successfully.")
            return redirect("applicants:applicant_detail", pk=application.applicant.pk)
    else:
        form = ApplicationScreeningForm(instance=application)
    return render(
        request,
        "applicants/application_screening.html",
        {"form": form, "application": application},
    )
