from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def api_health_view(request):
    return JsonResponse({
        "status": "ok",
        "service": "sirasante-api",
    })


urlpatterns = [
    path("admin/", admin.site.urls),

    path("", include("accounts.urls")),
    path("accounts/", include("accounts.urls")),

    path(
        "patients/",
        include("patients.urls", namespace="patients"),
    ),
    path("api/patients/", include("patients.api_urls")),

    path(
        "paiements/",
        include("paiements.urls", namespace="paiements"),
    ),
    path("api/paiements/", include("paiements.api_urls")),

    path("stock/", include("stock.urls", namespace="stock")),

    path("api/health/", api_health_view, name="api_health"),
    path("api-auth/", include("rest_framework.urls")),
]