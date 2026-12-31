from functools import wraps
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect

User = get_user_model()

ROLES_AUTORISES_STOCK = {
    User.Role.ADMIN,
    User.Role.GERANT_PHARMACIE,
    User.Role.MEDECIN_CHEF,
    User.Role.INFIRMIER,
    User.Role.SAGE_FEMME,
}


def gestion_stock_requis(view_func):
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

        if getattr(request.user, "is_superuser", False):
            return view_func(request, *args, **kwargs)

        role_utilisateur = getattr(request.user, "role", None)
        if role_utilisateur not in ROLES_AUTORISES_STOCK:
            libelle_role = (
                request.user.get_role_display()
                if hasattr(request.user, "get_role_display")
                else str(role_utilisateur)
            )
            message_refus = (
                f"Accès refusé : votre rôle ({libelle_role}) "
                "ne vous autorise pas à gérer ou délivrer le stock de médicaments."
            )
            messages.error(request, message_refus)
            raise PermissionDenied(message_refus)

        return view_func(request, *args, **kwargs)

    return _wrapped