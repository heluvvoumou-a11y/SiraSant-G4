from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.audit import enregistrer_action
from accounts.models import JournalAction
from accounts.permissions import (
    consultation_stock_requis,
    gestion_stock_ecriture_requis,
)
from .forms import MedicamentForm, MouvementStockForm
from .models import LotMedicament, Medicament, MouvementStock
from .permissions import gestion_stock_requis

def obtenir_lots_fefo(medicament):
    """
    Retourne les lots disponibles et non périmés,
    du plus proche au plus éloigné de leur date de péremption.
    """
    return LotMedicament.objects.filter(
        medicament=medicament,
        quantite__gt=0,
        date_peremption__gte=timezone.localdate(),
    ).order_by("date_peremption", "id")


@login_required
@gestion_stock_requis
def tableau_bord_stock_view(request):
    requete = (request.GET.get("q") or "").strip()
    medicaments_qs = Medicament.objects.order_by("nom", "code")

    if requete:
        medicaments_qs = medicaments_qs.filter(
            Q(code__icontains=requete) | Q(nom__icontains=requete)
        )

    mouvements = MouvementStock.objects.select_related(
        "medicament",
        "patient",
        "effectue_par",
    ).order_by("-date_mouvement", "-id")[:25]

    return render(
        request,
        "stock/tableau_bord.html",
        {
            "medicaments": medicaments_qs,
            "mouvements": mouvements,
            "requete": requete,
        },
    )


@login_required
@gestion_stock_requis
def creer_medicament_view(request):
    if request.method == "POST":
        form = MedicamentForm(request.POST)
        if form.is_valid():
            medicament = form.save()
            enregistrer_action(
                action=JournalAction.TypeAction.AUTRE,
                utilisateur=request.user,
                request=request,
                cible=medicament.code,
                details=(
                    f"Création du médicament {medicament.code} ({medicament.nom}) "
                    f"avec stock initial de {medicament.quantite_stock} {medicament.unite}."
                ),
            )
            messages.success(
                request,
                f"Médicament {medicament.code} — {medicament.nom} enregistré.",
            )
            return redirect("stock:tableau_bord")
    else:
        form = MedicamentForm()

    return render(
        request,
        "stock/creer_medicament.html",
        {"form": form},
    )


def _traiter_mouvement_stock(request, type_mouvement):
    if request.method == "POST":
        form = MouvementStockForm(request.POST, type_mouvement=type_mouvement)

        if form.is_valid():
            mouvement = form.save(commit=False)
            mouvement.type_mouvement = type_mouvement
            mouvement.effectue_par = request.user

            try:
                mouvement.save()
            except ValidationError as exc:
                for champ, erreurs in exc.message_dict.items():
                    for erreur in erreurs:
                        form.add_error(
                            None if champ == "__all__" else champ,
                            erreur,
                        )
            else:
                enregistrer_action(
                    action=JournalAction.TypeAction.AUTRE,
                    utilisateur=request.user,
                    request=request,
                    cible=mouvement.medicament.code,
                    details=(
                        f"{mouvement.get_type_mouvement_display()} de {mouvement.quantite} "
                        f"{mouvement.medicament.unite} sur {mouvement.medicament.code} "
                        f"(stock : {mouvement.quantite_avant} -> {mouvement.quantite_apres})."
                    ),
                )

                messages.success(
                    request,
                    f"{mouvement.get_type_mouvement_display()} enregistrée pour "
                    f"{mouvement.medicament.nom}. Nouveau stock : "
                    f"{mouvement.quantite_apres} {mouvement.medicament.unite}.",
                )
                return redirect("stock:tableau_bord")
    else:
        form = MouvementStockForm(type_mouvement=type_mouvement)

    titre = (
        "Enregistrer une entrée de médicament"
        if type_mouvement == MouvementStock.TypeMouvement.ENTREE
        else "Enregistrer une sortie / délivrance de médicament"
    )

    lots_fefo = LotMedicament.objects.none()

    if type_mouvement == MouvementStock.TypeMouvement.SORTIE:
        medicament_selectionne = None

        if request.method == "POST":
            medicament_selectionne = form.cleaned_data.get("medicament")
        else:
            medicament_id = request.GET.get("medicament")

            if medicament_id:
                try:
                    medicament_selectionne = Medicament.objects.filter(
                        pk=int(medicament_id)
                    ).first()
                except (TypeError, ValueError):
                    medicament_selectionne = None

        if medicament_selectionne:
            lots_fefo = obtenir_lots_fefo(medicament_selectionne)

    return render(
        request,
        "stock/mouvement_form.html",
        {
            "form": form,
            "titre": titre,
            "type_mouvement": type_mouvement,
            "lots_fefo": lots_fefo,
        },
    )


@login_required
@gestion_stock_requis
def entree_stock_view(request):
    return _traiter_mouvement_stock(
        request,
        MouvementStock.TypeMouvement.ENTREE,
    )


@login_required
@gestion_stock_requis
def sortie_stock_view(request):
    return _traiter_mouvement_stock(
        request,
        MouvementStock.TypeMouvement.SORTIE,
    )


@login_required
@gestion_stock_requis
def detail_medicament_view(request, medicament_id):
    medicament = get_object_or_404(Medicament, pk=medicament_id)

    mouvements = medicament.mouvements.select_related(
        "patient",
        "effectue_par",
    ).order_by("-date_mouvement", "-id")

    return render(
        request,
        "stock/detail_medicament.html",
        {
            "medicament": medicament,
            "mouvements": mouvements,
        },
    )


@login_required
@gestion_stock_requis
def alertes_stock_peremption_view(request):
    aujourd_hui = timezone.localdate()
    date_limite_60j = aujourd_hui + timedelta(days=60)

    medicaments_alerte_seuil = Medicament.objects.filter(
        actif=True,
        quantite_stock__lte=models.F("seuil_alerte"),
    )

    lots_alerte_peremption = LotMedicament.objects.select_related(
        "medicament"
    ).filter(
        medicament__actif=True,
        quantite__gt=0,
        date_peremption__lt=date_limite_60j,
    )

    return render(
        request,
        "stock/alertes.html",
        {
            "medicaments_alerte_seuil": medicaments_alerte_seuil,
            "lots_alerte_peremption": lots_alerte_peremption,
            "date_limite_60j": date_limite_60j,
        },
    )