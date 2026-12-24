from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone as dj_timezone
from django.views.decorators.http import require_POST
from accounts.decorators import role_required
from .forms import OVERLAP_MSG, ReportForm, SearchForm
from .models import Room, VacancyReport


@login_required
def search(request):
    form = SearchForm(request.GET or None)
    data = form.cleaned_data if form.is_valid() else {}
    day = data.get("date") or dj_timezone.localdate()
    at = data.get("time")

    reports = VacancyReport.objects.filter(
        date=day,
        room__building__is_active=True,
        room__is_accessible=True,
    ).select_related("room__building", "reporter")

    if data.get("building"):
        reports = reports.filter(room__building=data["building"])
    if data.get("floor") is not None:
        reports = reports.filter(room__floor=data["floor"])
    if data.get("room_type"):
        reports = reports.filter(room_type=data["room_type"])
    if at:
        reports = reports.filter(slot_start__lte=at, slot_end__gte=at)
    elif day == dj_timezone.localdate():
        reports = reports.filter(slot_end__gt=dj_timezone.localtime().time())

    reports = reports.order_by("room_id", "-created_at")

    results, seen = [], set()
    for r in reports:
        if at:
            if r.room_id in seen:
                continue
            seen.add(r.room_id)
        if r.is_vacant:
            results.append(r)
    results.sort(key=lambda r: (r.room.building.name, r.room.floor, r.room.name, r.slot_start))

    has_filters = any(request.GET.get(k) for k in ("building", "floor", "room_type", "date", "time"))
    aircon_count = sum(1 for r in results if r.room_type == VacancyReport.RoomType.AIRCON)
    open_count = len(results) - aircon_count

    return render(request, "search.html", {
        "form": form,
        "results": results,
        "day": day,
        "at": at,
        "has_filters": has_filters,
        "aircon_count": aircon_count,
        "open_count": open_count,
    })


def _save_locked(form, reporter=None):
    with transaction.atomic():
        room = Room.objects.select_for_update().get(pk=form.cleaned_data["room"].pk)
        overlaps = VacancyReport.overlapping_reports(
            reporter=reporter or form.instance.reporter,
            room=room,
            date=form.cleaned_data["date"],
            slot_start=form.cleaned_data["slot_start"],
            slot_end=form.cleaned_data["slot_end"],
            exclude_pk=form.instance.pk,
        )
        if overlaps.exists():
            form.add_error(None, OVERLAP_MSG)
            return False
        report = form.save(commit=False)
        if reporter is not None:
            report.reporter = reporter
        report.save()
        return True


@role_required("student", "staff")
def report_create(request):
    form = ReportForm(request.POST or None, user=request.user)
    if request.method == "POST":
        if form.is_valid() and _save_locked(form, reporter=request.user):
            messages.success(request, "Report submitted.")
            return redirect("dashboard_redirect")
        messages.error(request, "Please fix the errors below.")
    return render(request, "form.html", {
        "form": form,
        "title": "Report a room",
        "subtitle": "Share whether a classroom is vacant or occupied (8:00 AM – 7:00 PM).",
        "submit_label": "Submit report",
        "cancel_url": "dashboard_redirect",
    })


@role_required("student", "staff")
def report_edit(request, pk):
    report = get_object_or_404(VacancyReport, pk=pk, reporter=request.user)
    form = ReportForm(request.POST or None, instance=report, user=request.user)
    if request.method == "POST":
        if form.is_valid() and _save_locked(form):
            messages.success(request, "Report updated.")
            return redirect("dashboard_redirect")
        messages.error(request, "Please fix the errors below.")
    return render(request, "form.html", {
        "form": form,
        "title": "Edit report",
        "subtitle": f"Updating your report for {report.room}.",
        "submit_label": "Save changes",
        "cancel_url": "dashboard_redirect",
    })


@login_required
@require_POST
def report_delete(request, pk):
    if request.user.role == "admin":
        qs = VacancyReport.objects.all()
    else:
        qs = VacancyReport.objects.filter(reporter=request.user)
    report = get_object_or_404(qs, pk=pk)
    report.delete()
    messages.success(request, "Report deleted.")
    return redirect("dashboard_redirect")
