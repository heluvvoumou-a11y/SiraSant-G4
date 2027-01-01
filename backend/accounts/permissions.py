from functools import wraps
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect

User = get_user_model()


def roles_requis(*roles_autorises, autoriser_superuser=True, message_refus=None):
    """
    Vérifie que l'utilisateur est authentifié, actif et possède l'un des rôles autorisés.
    Lève PermissionDenied (403) avec un message clair en cas de refus.
    """
    roles_set = {getattr(r, "value", r) for r in roles_autorises}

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
    User.Role.RECEPTIONNISTE,
    User.Role.INFIRMIER,
    User.Role.SAGE_FEMME,
    User.Role.MEDECIN_CHEF,
    autoriser_superuser=True,
    message_refus="Accès refusé : votre rôle ne vous autorise pas à accéder aux dossiers patients.",
)

caisse_requis = roles_requis(
    User.Role.CAISSIER,
    User.Role.MEDECIN_CHEF,
    autoriser_superuser=True,
    message_refus="Accès refusé : cette opération de caisse est réservée au caissier ou au médecin-chef.",
)

medecin_chef_requis = roles_requis(
    User.Role.MEDECIN_CHEF,
    autoriser_superuser=True,
    message_refus="Accès refusé : cette page est réservée au médecin-chef.",
)

soins_requis = roles_requis(
    User.Role.INFIRMIER,
    User.Role.SAGE_FEMME,
    User.Role.MEDECIN_CHEF,
    autoriser_superuser=True,
    message_refus="Accès refusé : seuls l'infirmier, la sage-femme ou le médecin-chef peuvent gérer les consultations.",
)