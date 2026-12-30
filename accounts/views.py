from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import render, redirect
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.generic import CreateView


def login_view(request):
    if request.user.is_authenticated:
        return redirect("reports:dashboard")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            next_url = request.GET.get("next", reverse("reports:dashboard"))
            return redirect(next_url)
        return render(
            request,
            "accounts/login.html",
            {"error": "Invalid username or password."},
        )
    return render(request, "accounts/login.html")


@login_required
def logout_view(request):
    logout(request)
    return redirect("accounts:login")


@login_required
def home_view(request):
    return redirect("reports:dashboard")


class RoleRequiredMixin:
    """Mixin requiring the user to have one of the allowed roles."""

    allowed_roles = ()

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("accounts:login")
        try:
            role = request.user.profile.role
        except User.profile.RelatedObjectDoesNotExist:
            role = None
        if role not in self.allowed_roles:
            from django.http import HttpResponseForbidden

            return HttpResponseForbidden("You do not have permission to access this page.")
        return super().dispatch(request, *args, **kwargs)


def recruiter_required(view_func):
    @login_required
    def _wrapped(request, *args, **kwargs):
        try:
            role = request.user.profile.role
        except User.profile.RelatedObjectDoesNotExist:
            from django.http import HttpResponseForbidden

            return HttpResponseForbidden("Profile not found.")
        if role not in ("EMPLOYER", "ADMIN"):
            from django.http import HttpResponseForbidden

            return HttpResponseForbidden("Recruiter or administrator role required.")
        return view_func(request, *args, **kwargs)

    return _wrapped


def admin_required(view_func):
    @login_required
    def _wrapped(request, *args, **kwargs):
        try:
            role = request.user.profile.role
        except User.profile.RelatedObjectDoesNotExist:
            from django.http import HttpResponseForbidden

            return HttpResponseForbidden("Profile not found.")
        if role != "ADMIN":
            from django.http import HttpResponseForbidden

            return HttpResponseForbidden("Administrator role required.")
        return view_func(request, *args, **kwargs)

    return _wrapped
