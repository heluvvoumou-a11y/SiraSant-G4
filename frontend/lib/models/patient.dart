class Patient {
  final String id;
  final String matricule;
  final String nom;
  final String prenom;
  final String telephone;
  final String sexe;
  final String adresse;
  final String? dateNaissance;
  final String? groupage;
  final bool synchronise;

  const Patient({
    required this.id,
    required this.matricule,
    required this.nom,
    required this.prenom,
    required this.telephone,
    this.sexe = 'M',
    this.adresse = '',
    this.dateNaissance,
    this.groupage,
    this.synchronise = true,
  });

  String get nomComplet => '$prenom $nom'.trim();

  factory Patient.fromJson(Map<String, dynamic> json) {
    return Patient(
      id: (json['id'] ?? '').toString(),
      matricule: (json['matricule'] ?? json['code'] ?? 'PAT-000').toString(),
      nom: (json['nom'] ?? json['last_name'] ?? '').toString(),
      prenom: (json['prenom'] ?? json['first_name'] ?? '').toString(),
      telephone: (json['telephone'] ?? json['phone'] ?? '').toString(),
      sexe: (json['sexe'] ?? json['gender'] ?? 'M').toString(),
      adresse: (json['adresse'] ?? json['address'] ?? '').toString(),
      dateNaissance:
          json['date_naissance']?.toString() ?? json['birth_date']?.toString(),
      groupage:
          json['groupage_sanguin']?.toString() ??
          json['blood_group']?.toString(),
      synchronise: json['synchronise'] is bool
          ? json['synchronise'] as bool
          : true,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'matricule': matricule,
      'nom': nom,
      'prenom': prenom,
      'telephone': telephone,
      'sexe': sexe,
      'adresse': adresse,
      if (dateNaissance != null && dateNaissance!.isNotEmpty)
        'date_naissance': dateNaissance,
      if (groupage != null && groupage!.isNotEmpty)
        'groupage_sanguin': groupage,
      'synchronise': synchronise,
    };
  }
}
