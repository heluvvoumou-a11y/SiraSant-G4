from .models import JournalAction


def obtenir_ip_client(request):
    """Récupère l'adresse IP du client même derrière un reverse proxy."""
    if request is None:
        return None
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def enregistrer_action(
    *,
    action,
    utilisateur=None,
    request=None,
    cible="",
    details="",
):
    """Enregistre une action sensible dans le journal d'audit."""
    acteur = utilisateur
    if acteur is None and request is not None and getattr(request, "user", None) is not None:
        if request.user.is_authenticated:
            acteur = request.user

    return JournalAction.objects.create(
        utilisateur=acteur,
        action=action,
        cible=cible,
        details=details,
        adresse_ip=obtenir_ip_client(request),
    )