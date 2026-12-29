enum RoleUtilisateur {
  admin('ADMIN', 'Administrateur'),
  medecinChef('MEDECIN_CHEF', 'Médecin-chef'),
  infirmier('INFIRMIER', 'Infirmier'),
  sageFemme('SAGE_FEMME', 'Sage-femme'),
  receptionniste('RECEPTIONNISTE', 'Réceptionniste'),
  caissier('CAISSIER', 'Caissier'),
  gerantPharmacie('GERANT_PHARMACIE', 'Gérant de pharmacie');

  final String code;
  final String libelle;

  const RoleUtilisateur(this.code, this.libelle);

  static RoleUtilisateur fromCode(String? code) {
    return RoleUtilisateur.values.firstWhere(
      (r) => r.code == code,
      orElse: () => RoleUtilisateur.receptionniste,
    );
  }

  bool get peutGererStock =>
      this == admin ||
      this == gerantPharmacie ||
      this == medecinChef ||
      this == infirmier ||
      this == sageFemme;

  bool get peutEncaisser =>
      this == admin || this == medecinChef || this == caissier;

  bool get peutConsulter =>
      this == admin || this == medecinChef || this == infirmier || this == sageFemme;
}

class UtilisateurSession {
  final String username;
  final String nomComplet;
  final RoleUtilisateur role;
  final String? token;

  const UtilisateurSession({
    required this.username,
    required this.nomComplet,
    required this.role,
    this.token,
  });

  factory UtilisateurSession.fromJson(Map<String, dynamic> json) {
    return UtilisateurSession(
      username: (json['username'] ?? '').toString(),
      nomComplet: (json['nom_complet'] ?? json['full_name'] ?? json['username'] ?? 'Utilisateur').toString(),
      role: RoleUtilisateur.fromCode(json['role']?.toString()),
      token: json['token']?.toString() ?? json['access']?.toString(),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'username': username,
      'nom_complet': nomComplet,
      'role': role.code,
      'token': token,
    };
  }
}