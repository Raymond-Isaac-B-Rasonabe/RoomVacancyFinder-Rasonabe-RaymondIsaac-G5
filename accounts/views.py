from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from django.utils import timezone as dj_timezone
from .decorators import role_required
from .forms import SignUpForm, ProfileForm
from .models import User
from vacancies.models import Building, Room, VacancyReport


def signup(request):
    form = SignUpForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "Account created. You can log in now.")
            return redirect("login")
        messages.error(request, "Please fix the errors below.")
    return render(request, "form.html", {
        "form": form,
        "title": "Create an account",
        "subtitle": "Join Classroom Finder to search vacant rooms and share updates.",
        "submit_label": "Sign up",
        "auth_switch": {
            "text": "Already have an account?",
            "link_text": "Log in",
            "url_name": "login",
        },
    })


class CustomLoginView(LoginView):
    template_name = "form.html"
    extra_context = {
        "title": "Welcome back",
        "subtitle": "Sign in to find vacant rooms or manage your reports.",
        "submit_label": "Log in",
        "auth_switch": {
            "text": "Don't have an account yet?",
            "link_text": "Sign up",
            "url_name": "signup",
        },
    }
    redirect_authenticated_user = True

    def form_invalid(self, form):
        messages.error(self.request, "Invalid username or password.")
        return super().form_invalid(form)


class CustomLogoutView(LogoutView):
    def post(self, request, *args, **kwargs):
        messages.success(request, "You have been logged out.")
        return super().post(request, *args, **kwargs)


@login_required
def dashboard_redirect(request):
    if request.user.role == User.Role.ADMIN:
        return redirect("admin_dashboard")
    return redirect("user_dashboard")


@login_required
def profile(request):
    report_count = VacancyReport.objects.filter(reporter=request.user).count()
    return render(request, "profile.html", {"report_count": report_count})


@login_required
def profile_edit(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            return redirect("profile")
        messages.error(request, "Please fix the errors below.")
    return render(request, "form.html", {
        "form": form,
        "title": "Edit profile",
        "subtitle": "Update your name, email address, or contact number.",
        "submit_label": "Save changes",
        "cancel_url": "profile",
    })


class CustomPasswordChangeView(PasswordChangeView):
    template_name = "form.html"
    success_url = reverse_lazy("profile")
    extra_context = {
        "title": "Change password",
        "subtitle": "Enter your current password and choose a new one.",
        "submit_label": "Update password",
        "cancel_url": "profile",
    }

    def form_valid(self, form):
        messages.success(self.request, "Password updated.")
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Please fix the errors below.")
        return super().form_invalid(form)


@role_required("student", "staff")
def user_dashboard(request):
    reports = list(
        VacancyReport.objects.filter(reporter=request.user)
        .select_related("room__building")
    )
    vacant_count = sum(1 for r in reports if r.is_vacant)
    occupied_count = len(reports) - vacant_count
    return render(request, "user_dashboard.html", {
        "reports": reports,
        "total_count": len(reports),
        "vacant_count": vacant_count,
        "occupied_count": occupied_count,
    })


@role_required("admin")
def admin_dashboard(request):
    reports_qs = VacancyReport.objects.select_related("room__building", "reporter")
    selected_building = request.GET.get("building", "").strip()
    selected_status = request.GET.get("status", "").strip()

    if selected_building.isdigit():
        reports_qs = reports_qs.filter(room__building_id=int(selected_building))
    if selected_status == "vacant":
        reports_qs = reports_qs.filter(is_vacant=True)
    elif selected_status == "occupied":
        reports_qs = reports_qs.filter(is_vacant=False)

    today = dj_timezone.localdate()
    return render(request, "admin_dashboard.html", {
        "user_count": User.objects.count(),
        "building_count": Building.objects.filter(is_active=True).count(),
        "room_count": Room.objects.filter(building__is_active=True, is_accessible=True).count(),
        "vacant_today_count": VacancyReport.objects.filter(date=today, is_vacant=True).count(),
        "buildings": Building.objects.order_by("name"),
        "selected_building": selected_building,
        "selected_status": selected_status,
        "has_filters": bool(selected_building or selected_status),
        "reports": reports_qs[:50],
    })