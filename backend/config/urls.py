from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("accounts.urls")),
    path("patients/", include("patients.urls", namespace="patients")),
    path("accounts/", include("accounts.urls")),
    path("paiements/", include("paiements.urls", namespace="paiements")),
    path("stock/", include("stock.urls", namespace="stock")),
]