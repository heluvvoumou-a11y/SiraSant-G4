from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CreationCompteAdminForm, ModificationRoleForm
from .permissions import admin_requis

User = get_user_model()


@login_required
@admin_requis
def creer_compte_view(request):
    if request.method == "POST":
        form = CreationCompteAdminForm(request.POST)
        if form.is_valid():
            nouvel_utilisateur = form.save()
            messages.success(
                request,
                f"Compte '{nouvel_utilisateur.username}' créé avec le rôle {nouvel_utilisateur.get_role_display()}.",
            )
            return redirect("creer_compte")
    else:
        form = CreationCompteAdminForm()
    return render(request, "accounts/creer_compte.html", {"form": form})


@login_required
@admin_requis
def modifier_role_view(request, user_id):
    cible = get_object_or_404(User, pk=user_id)
    if request.method == "POST":
        form = ModificationRoleForm(request.POST, instance=cible)
        if form.is_valid():
            utilisateur_maj = form.save()
            messages.success(
                request,
                f"Rôle de '{utilisateur_maj.username}' mis à jour : {utilisateur_maj.get_role_display()}.",
            )
            return redirect("modifier_role", user_id=utilisateur_maj.pk)
    else:
        form = ModificationRoleForm(instance=cible)
    return render(
        request,
        "accounts/modifier_role.html",
        {"form": form, "cible": cible},
    )


def connexion_view(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_active:
            login(request, user)
            next_url = request.GET.get("next") or "creer_compte"
            return redirect(next_url)
        messages.error(request, "Identifiants invalides ou compte inactif.")
    return render(request, "accounts/connexion.html")


@login_required
def deconnexion_view(request):
    logout(request)
    messages.info(request, "Vous êtes déconnecté.")
    return redirect("login")