from django.contrib import admin
from django.http import HttpResponse
from django.urls import path, include
from django.views.generic import RedirectView
from vacancies.models import Building


def health(request):
    Building.objects.exists()
    return HttpResponse("ok", content_type="text/plain")


urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("health/", health, name="health"),
    path("", RedirectView.as_view(pattern_name="dashboard_redirect", permanent=False)),
    path("rooms/", include("vacancies.urls")),
]
