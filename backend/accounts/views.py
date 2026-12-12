from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from .audit import enregistrer_action
from .forms import CreationCompteAdminForm, ModificationRoleForm
from .models import JournalAction
from .permissions import admin_requis, medecin_chef_requis

User = get_user_model()


@login_required
@admin_requis
def creer_compte_view(request):
    if request.method == "POST":
        form = CreationCompteAdminForm(request.POST)
        if form.is_valid():
            nouvel_utilisateur = form.save()

            enregistrer_action(
                action=JournalAction.TypeAction.CREATION_COMPTE,
                utilisateur=request.user,
                request=request,
                cible=nouvel_utilisateur.username,
                details=f"Création du compte avec le rôle {nouvel_utilisateur.get_role_display()}.",
            )

            messages.success(
                request,
                f"Compte '{nouvel_utilisateur.username}' créé avec le rôle "
                f"{nouvel_utilisateur.get_role_display()}.",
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
        ancien_role = cible.get_role_display()
        form = ModificationRoleForm(request.POST, instance=cible)

        if form.is_valid():
            utilisateur_maj = form.save()

            enregistrer_action(
                action=JournalAction.TypeAction.MODIFICATION_ROLE,
                utilisateur=request.user,
                request=request,
                cible=utilisateur_maj.username,
                details=(
                    f"Ancien rôle : {ancien_role}. "
                    f"Nouveau rôle : {utilisateur_maj.get_role_display()}."
                ),
            )

            messages.success(
                request,
                f"Rôle de '{utilisateur_maj.username}' mis à jour : "
                f"{utilisateur_maj.get_role_display()}.",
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
    if request.user.is_authenticated:
        if request.user.role == User.Role.ADMIN:
            return redirect("creer_compte")
        return redirect("patients:liste_patients")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(request, username=username, password=password)

        if user is not None and user.is_active:
            login(request, user)

            enregistrer_action(
                action=JournalAction.TypeAction.CONNEXION,
                utilisateur=user,
                request=request,
                cible=user.username,
                details="Connexion réussie.",
            )

            next_url = request.GET.get("next")

            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)

            if user.role == User.Role.ADMIN:
                return redirect("creer_compte")

            return redirect("patients:liste_patients")

        messages.error(request, "Identifiants invalides ou compte inactif.")

    return render(request, "accounts/connexion.html")


@login_required
def deconnexion_view(request):
    utilisateur = request.user

    enregistrer_action(
        action=JournalAction.TypeAction.DECONNEXION,
        utilisateur=utilisateur,
        request=request,
        cible=utilisateur.username,
        details="Déconnexion.",
    )

    logout(request)
    messages.info(request, "Vous êtes déconnecté.")
    return redirect("login")



@login_required
@medecin_chef_requis
def journal_consultation_view(request):
    actions = JournalAction.objects.select_related("utilisateur").all()

    return render(
        request,
        "accounts/journal_consultation.html",
        {"actions": actions},
    )
