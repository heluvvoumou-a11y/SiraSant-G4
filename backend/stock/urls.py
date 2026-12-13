from django.urls import path
from . import views

app_name = "stock"

urlpatterns = [
    path("", views.tableau_bord_stock_view, name="tableau_bord"),
    path("medicaments/nouveau/", views.creer_medicament_view, name="creer_medicament"),
    path("medicaments/<int:medicament_id>/", views.detail_medicament_view, name="detail_medicament"),
    path("entree/", views.entree_stock_view, name="entree_stock"),
    path("sortie/", views.sortie_stock_view, name="sortie_stock"),
    path("alertes/", views.alertes_stock_peremption_view, name="alertes"),
]