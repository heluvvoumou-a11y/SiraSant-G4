class DashboardStats {
  final int totalPatients;
  final int consultationsJour;
  final int ticketsEnAttente;
  final int recettesJourFcfa;
  final int medicamentsEnAlerte;

  const DashboardStats({
    required this.totalPatients,
    required this.consultationsJour,
    required this.ticketsEnAttente,
    required this.recettesJourFcfa,
    required this.medicamentsEnAlerte,
  });

  factory DashboardStats.demo() {
    return const DashboardStats(
      totalPatients: 142,
      consultationsJour: 18,
      ticketsEnAttente: 4,
      recettesJourFcfa: 85000,
      medicamentsEnAlerte: 2,
    );
  }

  factory DashboardStats.fromJson(Map<String, dynamic> json) {
    return DashboardStats(
      totalPatients: _toInt(json['total_patients'], 142),
      consultationsJour: _toInt(json['consultations_jour'], 18),
      ticketsEnAttente: _toInt(json['tickets_en_attente'], 4),
      recettesJourFcfa: _toInt(json['recettes_jour_fcfa'], 85000),
      medicamentsEnAlerte: _toInt(json['medicaments_en_alerte'], 2),
    );
  }

  static int _toInt(dynamic valeur, int defaut) {
    if (valeur is int) return valeur;
    if (valeur is num) return valeur.toInt();
    return int.tryParse(valeur?.toString() ?? '') ?? defaut;
  }
}