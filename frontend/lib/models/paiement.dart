class TicketPaiement {
  final String id;
  final String numeroTicket;
  final String patientNom;
  final String prestation;
  final int montantFcfa;
  final String statut;
  final String? modePaiement;
  final String? referencePaiement;
  final bool synchronise;

  const TicketPaiement({
    required this.id,
    required this.numeroTicket,
    required this.patientNom,
    required this.prestation,
    required this.montantFcfa,
    this.statut = 'EN_ATTENTE',
    this.modePaiement,
    this.referencePaiement,
    this.synchronise = true,
  });

  bool get estPaye => statut == 'PAYE';

  TicketPaiement copyWith({
    String? statut,
    String? modePaiement,
    String? referencePaiement,
    bool? synchronise,
  }) {
    return TicketPaiement(
      id: id,
      numeroTicket: numeroTicket,
      patientNom: patientNom,
      prestation: prestation,
      montantFcfa: montantFcfa,
      statut: statut ?? this.statut,
      modePaiement: modePaiement ?? this.modePaiement,
      referencePaiement: referencePaiement ?? this.referencePaiement,
      synchronise: synchronise ?? this.synchronise,
    );
  }

  factory TicketPaiement.fromJson(Map<String, dynamic> json) {
    return TicketPaiement(
      id: (json['id'] ?? '').toString(),
      numeroTicket: (json['numero_ticket'] ?? json['reference'] ?? 'TCK-000')
          .toString(),
      patientNom: (json['patient_nom'] ?? json['patient'] ?? 'Patient')
          .toString(),
      prestation: (json['prestation'] ?? json['libelle'] ?? 'Consultation')
          .toString(),
      montantFcfa: _toInt(json['montant'] ?? json['montant_fcfa'], 0),
      statut: (json['statut'] ?? json['status'] ?? 'EN_ATTENTE').toString(),
      modePaiement: json['mode_paiement']?.toString(),
      referencePaiement: json['reference_paiement']?.toString(),
      synchronise: json['synchronise'] is bool
          ? json['synchronise'] as bool
          : true,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'numero_ticket': numeroTicket,
      'patient_nom': patientNom,
      'prestation': prestation,
      'montant_fcfa': montantFcfa,
      'statut': statut,
      if (modePaiement != null) 'mode_paiement': modePaiement,
      if (referencePaiement != null) 'reference_paiement': referencePaiement,
      'synchronise': synchronise,
    };
  }

  static int _toInt(dynamic val, int defaut) {
    if (val is int) return val;
    if (val is num) return val.toInt();
    if (val is String) {
      return double.tryParse(val)?.toInt() ?? defaut;
    }
    return defaut;
  }
}