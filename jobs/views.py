from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.contrib import messages
from django.db.models import Q

from .models import JobPosting
from .forms import JobPostingForm


@login_required
def job_list(request):
    jobs = JobPosting.objects.select_related("created_by__user").all()

    # Search
    search_query = request.GET.get("search", "").strip()
    if search_query:
        jobs = jobs.filter(
            Q(title__icontains=search_query)
            | Q(department__icontains=search_query)
            | Q(location__icontains=search_query)
            | Q(required_skills__icontains=search_query)
            | Q(external_reference__icontains=search_query)
        )

    # Filter by posting status
    status_filter = request.GET.get("status", "").strip()
    if status_filter:
        jobs = jobs.filter(posting_status=status_filter)

    # Filter by employment type
    type_filter = request.GET.get("employment_type", "").strip()
    if type_filter:
        jobs = jobs.filter(employment_type=type_filter)

    jobs = jobs.order_by("-posting_date")

    paginator = Paginator(jobs, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "page_obj": page_obj,
        "jobs": page_obj.object_list,
        "search_query": search_query,
        "status_filter": status_filter,
        "type_filter": type_filter,
        "posting_statuses": JobPosting.PostingStatus.choices,
        "employment_types": JobPosting.EmploymentType.choices,
    }
    return render(request, "jobs/job_list.html", context)


@login_required
def job_detail(request, pk):
    job = get_object_or_404(JobPosting.objects.select_related("created_by__user"), pk=pk)
    return render(request, "jobs/job_detail.html", {"job": job})


@login_required
def job_create(request):
    if request.method == "POST":
        form = JobPostingForm(request.POST)
        if form.is_valid():
            job = form.save(commit=False)
            # Link to the current user's profile if available
            try:
                job.created_by = request.user.profile
            except AttributeError:
                pass
            job.save()
            messages.success(request, "Job posting created successfully.")
            return redirect("jobs:job_detail", pk=job.pk)
    else:
        form = JobPostingForm()
    return render(request, "jobs/job_form.html", {"form": form, "action": "Create"})


@login_required
def job_update(request, pk):
    job = get_object_or_404(JobPosting, pk=pk)
    if request.method == "POST":
        form = JobPostingForm(request.POST, instance=job)
        if form.is_valid():
            form.save()
            messages.success(request, "Job posting updated successfully.")
            return redirect("jobs:job_detail", pk=job.pk)
    else:
        form = JobPostingForm(instance=job)
    return render(request, "jobs/job_form.html", {"form": form, "action": "Update", "job": job})


@login_required
def job_delete(request, pk):
    job = get_object_or_404(JobPosting, pk=pk)
    if request.method == "POST":
        job.delete()
        messages.success(request, "Job posting deleted successfully.")
        return redirect("jobs:job_list")
    return render(request, "jobs/job_delete_confirm.html", {"job": job})
