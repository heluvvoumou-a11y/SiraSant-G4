import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import '../core/api_config.dart';
import '../models/consultation.dart';
import '../models/utilisateur.dart';

class ConsultationService {
  static const String _cleConsultationsLocales = 'sirasante_consultations_locales';

  static const List<Consultation> _consultationsDemo = [
    Consultation(
      id: '1',
      reference: 'CONS-2026-001',
      patientNom: 'Aminata Diallo',
      patientMatricule: 'PAT-2026-001',
      praticienNom: 'Dr Koné',
      motif: 'Fièvre et céphalées depuis 48h',
      diagnostic: 'Suspicion de paludisme simple',
      prescription: 'CTA selon protocole + Paracétamol 500mg',
      dateConsultation: '2026-12-16',
      statut: 'TERMINEE',
    ),
    Consultation(
      id: '2',
      reference: 'CONS-2026-002',
      patientNom: 'Moussa Traoré',
      patientMatricule: 'PAT-2026-002',
      praticienNom: 'Dr Koné',
      motif: 'Douleurs abdominales modérées',
      diagnostic: 'Gastrite légère à surveiller',
      prescription: 'Pansemant gastrique + régime adapté',
      dateConsultation: '2026-12-16',
      statut: 'EN_COURS',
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

  Future<List<Consultation>> chargerConsultations(UtilisateurSession session) async {
    try {
      final uri = Uri.parse('${ApiConfig.baseUrl}/consultations/');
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

        final consultations =
            _extraireMaps(listeBrute).map(Consultation.fromJson).toList();
        await _sauvegarderLocales(consultations);
        return consultations;
      }
    } catch (_) {
      // Repli sur le cache local / données démo
    }

    return _chargerLocales();
  }

  Future<Consultation> creerConsultation({
    required UtilisateurSession session,
    required String patientNom,
    required String patientMatricule,
    required String motif,
    required String diagnostic,
    required String prescription,
    required String statut,
  }) async {
    final maintenant = DateTime.now();
    final suffixe = (maintenant.millisecondsSinceEpoch % 10000)
        .toString()
        .padLeft(4, '0');
    final dateStr =
        '${maintenant.year}-${maintenant.month.toString().padLeft(2, '0')}-${maintenant.day.toString().padLeft(2, '0')}';

    final nouvelleLocale = Consultation(
      id: 'loc-${maintenant.millisecondsSinceEpoch}',
      reference: 'CONS-${maintenant.year}-$suffixe',
      patientNom: patientNom.trim(),
      patientMatricule: patientMatricule.trim().isEmpty
          ? 'PAT-LOCAL'
          : patientMatricule.trim(),
      praticienNom: session.nomComplet,
      motif: motif.trim(),
      diagnostic: diagnostic.trim(),
      prescription: prescription.trim(),
      dateConsultation: dateStr,
      statut: statut,
      synchronise: false,
    );

    try {
      final uri = Uri.parse('${ApiConfig.baseUrl}/consultations/');
      final reponse = await http
          .post(
            uri,
            headers: _headers(session),
            body: jsonEncode(nouvelleLocale.toJson()),
          )
          .timeout(ApiConfig.timeout);

      if (reponse.statusCode == 200 || reponse.statusCode == 201) {
        final data = jsonDecode(reponse.body);
        final serveur = data is Map
            ? Consultation.fromJson({
                ...Map<String, dynamic>.from(data),
                'synchronise': true,
              })
            : nouvelleLocale;
        await _ajouterAuCache(serveur);
        return serveur;
      }
    } catch (_) {
      // Sauvegarde locale en mode hors-ligne
    }

    await _ajouterAuCache(nouvelleLocale);
    return nouvelleLocale;
  }

  Future<List<Consultation>> _chargerLocales() async {
    final prefs = await SharedPreferences.getInstance();
    final brut = prefs.getString(_cleConsultationsLocales);
    if (brut == null || brut.isEmpty) {
      await _sauvegarderLocales(_consultationsDemo);
      return List<Consultation>.from(_consultationsDemo);
    }

    try {
      final decoded = jsonDecode(brut);
      return _extraireMaps(decoded).map(Consultation.fromJson).toList();
    } catch (_) {
      return List<Consultation>.from(_consultationsDemo);
    }
  }

  Future<void> _sauvegarderLocales(List<Consultation> consultations) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(
      _cleConsultationsLocales,
      jsonEncode(consultations.map((c) => c.toJson()).toList()),
    );
  }

  Future<void> _ajouterAuCache(Consultation consultation) async {
    final actuelles = await _chargerLocales();
    await _sauvegarderLocales([consultation, ...actuelles]);
  }
}