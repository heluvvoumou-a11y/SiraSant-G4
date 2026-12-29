from functools import wraps

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect

User = get_user_model()


def roles_requis(*roles_autorises, autoriser_superuser=True, message_refus=None):
    """
    Vérifie que l'utilisateur est authentifié, actif et possède
    l'un des rôles autorisés.
    """
    roles_set = {getattr(role, "value", role) for role in roles_autorises}

    def decorateur(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect("login")

            if not getattr(request.user, "is_active", True):
                messages.error(
                    request,
                    "Votre compte est désactivé. Veuillez contacter l'administrateur.",
                )
                return redirect("login")

            if (
                autoriser_superuser
                and getattr(request.user, "is_superuser", False)
            ):
                return view_func(request, *args, **kwargs)

            role_utilisateur = getattr(request.user, "role", None)

            if role_utilisateur not in roles_set:
                libelle_role = (
                    request.user.get_role_display()
                    if hasattr(request.user, "get_role_display")
                    else str(role_utilisateur)
                )

                texte_refus = message_refus or (
                    f"Accès refusé : votre rôle ({libelle_role}) "
                    "ne vous autorise pas à accéder à cette page."
                )

                messages.error(request, texte_refus)
                raise PermissionDenied(texte_refus)

            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorateur


admin_requis = roles_requis(
    User.Role.ADMIN,
    autoriser_superuser=True,
    message_refus="Accès refusé : cette action est réservée à l'administrateur.",
)


accueil_et_soins_requis = roles_requis(
    User.Role.ADMIN,
    User.Role.RECEPTIONNISTE,
    User.Role.INFIRMIER,
    User.Role.SAGE_FEMME,
    User.Role.MEDECIN_CHEF,
    autoriser_superuser=True,
    message_refus="Accès refusé : votre rôle ne vous autorise pas à accéder aux dossiers patients.",
)


caisse_requis = roles_requis(
    User.Role.ADMIN,
    User.Role.CAISSIER,
    User.Role.MEDECIN_CHEF,
    autoriser_superuser=True,
    message_refus="Accès refusé : cette opération de caisse est réservée au caissier, au médecin-chef ou à l'administrateur.",
)


medecin_chef_requis = roles_requis(
    User.Role.ADMIN,
    User.Role.MEDECIN_CHEF,
    autoriser_superuser=True,
    message_refus="Accès refusé : cette page est réservée au médecin-chef ou à l'administrateur.",
)



from functools import wraps

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from rest_framework.permissions import BasePermission

User = get_user_model()


def roles_requis(*roles_autorises, autoriser_superuser=True, message_refus=None):
    """
    Vérifie que l'utilisateur est authentifié, actif et possède
    l'un des rôles autorisés.
    """
    roles_set = {getattr(role, "value", role) for role in roles_autorises}

    def decorateur(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect("login")

            if not getattr(request.user, "is_active", True):
                messages.error(
                    request,
                    "Votre compte est désactivé. Veuillez contacter l'administrateur.",
                )
                return redirect("login")

            if autoriser_superuser and getattr(request.user, "is_superuser", False):
                return view_func(request, *args, **kwargs)

            role_utilisateur = getattr(request.user, "role", None)

            if role_utilisateur not in roles_set:
                libelle_role = (
                    request.user.get_role_display()
                    if hasattr(request.user, "get_role_display")
                    else str(role_utilisateur)
                )

                texte_refus = message_refus or (
                    f"Accès refusé : votre rôle ({libelle_role}) "
                    "ne vous autorise pas à accéder à cette page."
                )

                messages.error(request, texte_refus)
                raise PermissionDenied(texte_refus)

            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorateur


admin_requis = roles_requis(
    User.Role.ADMIN,
    autoriser_superuser=True,
    message_refus="Accès refusé : cette action est réservée à l'administrateur.",
)

accueil_et_soins_requis = roles_requis(
    User.Role.ADMIN,
    User.Role.RECEPTIONNISTE,
    User.Role.INFIRMIER,
    User.Role.SAGE_FEMME,
    User.Role.MEDECIN_CHEF,
    autoriser_superuser=True,
    message_refus="Accès refusé : votre rôle ne vous autorise pas à accéder aux dossiers patients.",
)

caisse_requis = roles_requis(
    User.Role.ADMIN,
    User.Role.CAISSIER,
    User.Role.MEDECIN_CHEF,
    autoriser_superuser=True,
    message_refus="Accès refusé : cette opération de caisse est réservée au caissier, au médecin-chef ou à l'administrateur.",
)

medecin_chef_requis = roles_requis(
    User.Role.ADMIN,
    User.Role.MEDECIN_CHEF,
    autoriser_superuser=True,
    message_refus="Accès refusé : cette page est réservée au médecin-chef ou à l'administrateur.",
)

pharmacie_requis = roles_requis(
    User.Role.ADMIN,
    User.Role.GERANT_PHARMACIE,
    User.Role.MEDECIN_CHEF,
    autoriser_superuser=True,
    message_refus="Accès refusé : cette action est réservée au gérant de pharmacie, au médecin-chef ou à l'administrateur.",
)


def _role_utilisateur(user) -> str | None:
    if not user or not getattr(user, "is_authenticated", False):
        return None
    if not getattr(user, "is_active", True):
        return None
    if getattr(user, "is_superuser", False):
        return User.Role.ADMIN.value
    role = getattr(user, "role", None)
    return getattr(role, "value", role)


class EstAdminAPI(BasePermission):
    """Réservé à l'administrateur pour la création de comptes et l'attribution de rôles."""

    message = "Accès refusé : cette action est réservée à l'administrateur."

    def has_permission(self, request, view):
        return _role_utilisateur(request.user) == User.Role.ADMIN.value


class PermissionActionRole(BasePermission):
    """
    Distingue explicitement :
    - consultation (`view`) : GET, HEAD, OPTIONS
    - création (`add`)     : POST
    - modification (`change`) : PUT, PATCH
    - suppression (`delete`)  : DELETE
    """

    METHOD_TO_ACTION = {
        "GET": "view",
        "HEAD": "view",
        "OPTIONS": "view",
        "POST": "add",
        "PUT": "change",
        "PATCH": "change",
        "DELETE": "delete",
    }

    message = "Accès refusé : votre rôle ne permet pas cette opération."

    def has_permission(self, request, view):
        role = _role_utilisateur(request.user)
        if not role:
            return False
        if role == User.Role.ADMIN.value:
            return True

        action = self.METHOD_TO_ACTION.get(request.method)
        if not action:
            return False

        matrice = getattr(view, "permissions_par_role", {})
        actions_autorisees = matrice.get(role, set())
        return action in actions_autorisees


class PermissionPharmacieAPI(PermissionActionRole):
    """
    Matrice par défaut pour le module pharmacie/stock :
    - GERANT_PHARMACIE : consultation, création, modification (pas de suppression par défaut)
    - MEDECIN_CHEF / INFIRMIER / SAGE_FEMME : consultation uniquement
    """

    message = "Accès refusé : droits insuffisants sur le stock pharmaceutique."

    def has_permission(self, request, view):
        if not getattr(view, "permissions_par_role", None):
            view = type(
                "VueStockTemp",
                (),
                {
                    "permissions_par_role": {
                        User.Role.GERANT_PHARMACIE.value: {"view", "add", "change"},
                        User.Role.MEDECIN_CHEF.value: {"view"},
                        User.Role.INFIRMIER.value: {"view"},
                        User.Role.SAGE_FEMME.value: {"view"},
                    }
                },
            )
        return super().has_permission(request, view)




from django.contrib.auth.decorators import user_passes_test


def _a_permission_stock(user, codenames):
    if not user or not user.is_authenticated:
        return False
    if getattr(user, "role", None) == "ADMIN" or user.is_superuser:
        return True
    if getattr(user, "role", None) == "GERANT_PHARMACIE":
        return set(codenames).issubset({"view", "add", "change"})
    if getattr(user, "role", None) in {"MEDECIN_CHEF", "INFIRMIER", "SAGE_FEMME"}:
        return set(codenames).issubset({"view"})
    return False


def consultation_stock_requis(view_func):
    return user_passes_test(lambda u: _a_permission_stock(u, ("view",)), login_url=None)(view_func)


def gestion_stock_ecriture_requis(view_func):
    return user_passes_test(
        lambda u: _a_permission_stock(u, ("view", "add", "change")),
        login_url=None,
    )(view_func)


from functools import wraps
from django.http import HttpResponseForbidden
from rest_framework.permissions import BasePermission


class EstAdminAPI(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and (user.is_superuser or getattr(user, "role", None) == "ADMIN")
        )


def admin_requis(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        user = request.user
        if not user.is_authenticated:
            return HttpResponseForbidden("Authentification requise.")
        if not (user.is_superuser or getattr(user, "role", None) == "ADMIN"):
            return HttpResponseForbidden("Accès réservé à l'administrateur.")
        return view_func(request, *args, **kwargs)

    return _wrapped