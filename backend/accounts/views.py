from django.shortcuts import render

# Create your views here.
from functools import wraps
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render

from .forms import CreationCompteAdminForm

User = get_user_model()


def admin_requis(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("login")
        if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
            raise PermissionDenied("Accès réservé à l'administrateur.")
        return view_func(request, *args, **kwargs)
    return _wrapped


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

from django.shortcuts import get_object_or_404
from .forms import CreationCompteAdminForm, ModificationRoleForm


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


from django.contrib.auth import authenticate, login, logout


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

from .audit import enregistrer_action
from .models import JournalAction


def exemple_connexion_reussie(request, user):
    enregistrer_action(
        action=JournalAction.TypeAction.CONNEXION,
        utilisateur=user,
        request=request,
        cible=f"User:{user.pk} ({user.username})",
        details=f"Connexion réussie avec le rôle {getattr(user, 'role', 'N/A')}.",
    )


def exemple_modification_role(request, utilisateur_cible, ancien_role, nouveau_role):
    enregistrer_action(
        action=JournalAction.TypeAction.MODIFICATION_ROLE,
        request=request,
        cible=f"User:{utilisateur_cible.pk} ({utilisateur_cible.username})",
        details=f"Rôle modifié de '{ancien_role}' vers '{nouveau_role}'.",
    )