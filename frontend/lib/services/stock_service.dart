import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import '../core/api_config.dart';
import '../models/medicament.dart';
import '../models/utilisateur.dart';

class StockService {
  static const String _cleStockLocal = 'sirasante_stock_medicaments';

  static const List<Medicament> _medicamentsDemo = [
    Medicament(
      id: '1',
      code: 'MED-001',
      nom: 'Paracétamol 500 mg',
      forme: 'Comprimé',
      quantiteStock: 120,
      seuilAlerte: 25,
      prixUnitaireFcfa: 500,
    ),
    Medicament(
      id: '2',
      code: 'MED-002',
      nom: 'Amoxicilline 500 mg',
      forme: 'Gélule',
      quantiteStock: 14,
      seuilAlerte: 20,
      prixUnitaireFcfa: 1000,
    ),
    Medicament(
      id: '3',
      code: 'MED-003',
      nom: 'Artéméther + Luméfantrine',
      forme: 'Boîte CTA',
      quantiteStock: 8,
      seuilAlerte: 15,
      prixUnitaireFcfa: 1500,
    ),
  ];

  Map<String, String> _headers(UtilisateurSession session) {
    return {
      'Content-Type': 'application/json',
      if (session.token != null && !session.token!.startsWith('local-session-'))
        'Authorization': 'Bearer ${session.token}',
    };
  }

  List<Map<String, dynamic>> _extraireMaps(dynamic source) {
    if (source is! List) return [];
    return source
        .whereType<Map>()
        .map((item) => Map<String, dynamic>.from(item))
        .toList();
  }

  Future<List<Medicament>> chargerMedicaments(UtilisateurSession session) async {
    try {
      final uri = Uri.parse('${ApiConfig.baseUrl}/stock/medicaments/');
      final reponse = await http
          .get(uri, headers: _headers(session))
          .timeout(ApiConfig.timeout);

      if (reponse.statusCode == 200) {
        final decoded = jsonDecode(reponse.body);
        final listeBrute = decoded is List
            ? decoded
            : (decoded is Map && decoded['results'] is List
                ? decoded['results'] as List
                : <dynamic>[]);

        final liste = _extraireMaps(listeBrute).map(Medicament.fromJson).toList();
        await _sauvegarderLocaux(liste);
        return liste;
      }
    } catch (_) {
      // Repli sur le cache local / démo
    }

    return _chargerLocaux();
  }

  Future<Medicament> enregistrerMouvement({
    required UtilisateurSession session,
    required Medicament medicament,
    required String typeMouvement,
    required int quantite,
  }) async {
    if (quantite <= 0) {
      throw Exception('La quantité doit être supérieure à zéro.');
    }

    final estSortie = typeMouvement == 'SORTIE';
    final nouvelleQuantite = estSortie
        ? medicament.quantiteStock - quantite
        : medicament.quantiteStock + quantite;

    if (nouvelleQuantite < 0) {
      throw Exception(
        'Stock insuffisant : disponible ${medicament.quantiteStock}, demandé $quantite.',
      );
    }

    var synchronise = false;
    try {
      final uri = Uri.parse(
        '${ApiConfig.baseUrl}/stock/medicaments/${medicament.id}/mouvement/',
      );
      final reponse = await http
          .post(
            uri,
            headers: _headers(session),
            body: jsonEncode({
              'type_mouvement': typeMouvement,
              'quantite': quantite,
            }),
          )
          .timeout(ApiConfig.timeout);

      if (reponse.statusCode == 200 || reponse.statusCode == 201) {
        synchronise = true;
      }
    } catch (_) {
      // Sauvegarde locale en mode hors-ligne
    }

    final misAJour = medicament.copyWith(
      quantiteStock: nouvelleQuantite,
      synchronise: synchronise,
    );

    final actuels = await _chargerLocaux();
    final modifie = actuels
        .map((m) => m.id == medicament.id ? misAJour : m)
        .toList();
    await _sauvegarderLocaux(modifie);
    return misAJour;
  }

  Future<List<Medicament>> _chargerLocaux() async {
    final prefs = await SharedPreferences.getInstance();
    final brut = prefs.getString(_cleStockLocal);
    if (brut == null || brut.isEmpty) {
      await _sauvegarderLocaux(_medicamentsDemo);
      return List<Medicament>.from(_medicamentsDemo);
    }

    try {
      final decoded = jsonDecode(brut);
      return _extraireMaps(decoded).map(Medicament.fromJson).toList();
    } catch (_) {
      return List<Medicament>.from(_medicamentsDemo);
    }
  }

  Future<void> _sauvegarderLocaux(List<Medicament> liste) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(
      _cleStockLocal,
      jsonEncode(liste.map((m) => m.toJson()).toList()),
    );
  }
}