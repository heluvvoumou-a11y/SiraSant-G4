class Consultation {
  final String id;
  final String reference;
  final String patientNom;
  final String patientMatricule;
  final String praticienNom;
  final String motif;
  final String diagnostic;
  final String prescription;
  final String dateConsultation;
  final String statut;
  final bool synchronise;

  const Consultation({
    required this.id,
    required this.reference,
    required this.patientNom,
    required this.patientMatricule,
    required this.praticienNom,
    required this.motif,
    this.diagnostic = '',
    this.prescription = '',
    required this.dateConsultation,
    this.statut = 'TERMINEE',
    this.synchronise = true,
  });

  factory Consultation.fromJson(Map<String, dynamic> json) {
    return Consultation(
      id: (json['id'] ?? '').toString(),
      reference: (json['reference'] ?? json['code'] ?? 'CONS-000').toString(),
      patientNom: (json['patient_nom'] ?? json['patient_name'] ?? 'Patient')
          .toString(),
      patientMatricule:
          (json['patient_matricule'] ?? json['patient_code'] ?? 'PAT-000')
              .toString(),
      praticienNom:
          (json['praticien_nom'] ??
                  json['medecin'] ??
                  json['praticien'] ??
                  'Soignant')
              .toString(),
      motif: (json['motif'] ?? json['reason'] ?? '').toString(),
      diagnostic: (json['diagnostic'] ?? json['diagnosis'] ?? '').toString(),
      prescription: (json['prescription'] ?? '').toString(),
      dateConsultation:
          (json['date_consultation'] ?? json['created_at'] ?? '2026-12-16')
              .toString(),
      statut: (json['statut'] ?? json['status'] ?? 'TERMINEE').toString(),
      synchronise: json['synchronise'] is bool
          ? json['synchronise'] as bool
          : true,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'reference': reference,
      'patient_nom': patientNom,
      'patient_matricule': patientMatricule,
      'praticien_nom': praticienNom,
      'motif': motif,
      'diagnostic': diagnostic,
      'prescription': prescription,
      'date_consultation': dateConsultation,
      'statut': statut,
      'synchronise': synchronise,
    };
  }
}
