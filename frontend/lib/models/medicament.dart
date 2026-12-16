class Medicament {
  final String id;
  final String code;
  final String nom;
  final String forme;
  final int quantiteStock;
  final int seuilAlerte;
  final int prixUnitaireFcfa;
  final bool synchronise;

  const Medicament({
    required this.id,
    required this.code,
    required this.nom,
    this.forme = 'Comprimé',
    required this.quantiteStock,
    required this.seuilAlerte,
    this.prixUnitaireFcfa = 0,
    this.synchronise = true,
  });

  bool get estEnAlerte => quantiteStock <= seuilAlerte;

  Medicament copyWith({int? quantiteStock, bool? synchronise}) {
    return Medicament(
      id: id,
      code: code,
      nom: nom,
      forme: forme,
      quantiteStock: quantiteStock ?? this.quantiteStock,
      seuilAlerte: seuilAlerte,
      prixUnitaireFcfa: prixUnitaireFcfa,
      synchronise: synchronise ?? this.synchronise,
    );
  }

  factory Medicament.fromJson(Map<String, dynamic> json) {
    return Medicament(
      id: (json['id'] ?? '').toString(),
      code: (json['code'] ?? 'MED-000').toString(),
      nom: (json['nom'] ?? json['name'] ?? 'Médicament').toString(),
      forme: (json['forme'] ?? json['form'] ?? 'Comprimé').toString(),
      quantiteStock: _toInt(json['quantite_stock'] ?? json['quantite'], 0),
      seuilAlerte: _toInt(json['seuil_alerte'] ?? json['seuil'], 10),
      prixUnitaireFcfa: _toInt(json['prix_unitaire'] ?? json['prix'], 0),
      synchronise: json['synchronise'] is bool
          ? json['synchronise'] as bool
          : true,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'code': code,
      'nom': nom,
      'forme': forme,
      'quantite_stock': quantiteStock,
      'seuil_alerte': seuilAlerte,
      'prix_unitaire': prixUnitaireFcfa,
      'synchronise': synchronise,
    };
  }

  static int _toInt(dynamic val, int defaut) {
    if (val is int) return val;
    if (val is num) return val.toInt();
    return int.tryParse(val?.toString() ?? '') ?? defaut;
  }
}
