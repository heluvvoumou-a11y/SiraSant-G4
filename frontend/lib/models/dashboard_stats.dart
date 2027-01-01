class DashboardStats {
  final int patientsRecusJour;
  final int consultationsJour;
  final int? ticketsEnAttente;
  final int? recettesJourFcfa;
  final int? medicamentsEnAlerte;
  final int? mouvementsStockJour;

  const DashboardStats({
    required this.patientsRecusJour,
    required this.consultationsJour,
    this.ticketsEnAttente,
    this.recettesJourFcfa,
    this.medicamentsEnAlerte,
    this.mouvementsStockJour,
  });

  // Compatibilité temporaire avec l'ancien écran.
  int get totalPatients => patientsRecusJour;

  // Valeurs neutres pour l'ancien mécanisme de démonstration.
  factory DashboardStats.demo() {
    return const DashboardStats(
      patientsRecusJour: 0,
      consultationsJour: 0,
      ticketsEnAttente: 0,
      recettesJourFcfa: 0,
      medicamentsEnAlerte: 0,
      mouvementsStockJour: 0,
    );
  }

  factory DashboardStats.fromJson(Map<String, dynamic> json) {
    return DashboardStats(
      patientsRecusJour: _toInt(json['patients_recus_jour']) ?? 0,
      consultationsJour: _toInt(json['consultations_jour']) ?? 0,
      ticketsEnAttente: _toInt(json['tickets_en_attente']),
      recettesJourFcfa: _toInt(json['recettes_jour_fcfa']),
      medicamentsEnAlerte: _toInt(json['medicaments_en_alerte']),
      mouvementsStockJour: _toInt(json['mouvements_stock_jour']),
    );
  }

  static int? _toInt(dynamic valeur) {
    if (valeur == null) return null;
    if (valeur is int) return valeur;
    if (valeur is num) return valeur.toInt();

    return int.tryParse(valeur.toString());
  }
}