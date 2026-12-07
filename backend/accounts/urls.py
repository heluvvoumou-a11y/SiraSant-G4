from django.urls import path
from . import views

urlpatterns = [
    path("comptes/nouveau/", views.creer_compte_view, name="creer_compte"),
]