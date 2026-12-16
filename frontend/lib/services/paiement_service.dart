import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import '../core/api_config.dart';
import '../models/paiement.dart';
import '../models/utilisateur.dart';

class PaiementService {
  static const String _cleTicketsLocaux = 'sirasante_tickets_paiements';

  static const List<TicketPaiement> _ticketsDemo = [
    TicketPaiement(
      id: '1',
      numeroTicket: 'TCK-2026-0001',
      patientNom: 'Aminata Diallo',
      prestation: 'Consultation générale',
      montantFcfa: 2500,
      statut: 'EN_ATTENTE',
    ),
    TicketPaiement(
      id: '2',
      numeroTicket: 'TCK-2026-0002',
      patientNom: 'Moussa Traoré',
      prestation: 'Soins infirmiers',
      montantFcfa: 4000,
      statut: 'PAYE',
      modePaiement: 'ESPECES',
      referencePaiement: 'REC-2026-00001',
    ),
    TicketPaiement(
      id: '3',
      numeroTicket: 'TCK-2026-0003',
      patientNom: 'Fatoumata Coulibaly',
      prestation: 'Consultation prénatale',
      montantFcfa: 3500,
      statut: 'EN_ATTENTE',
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

  Future<List<TicketPaiement>> chargerTickets(
    UtilisateurSession session,
  ) async {
    try {
      final uri = Uri.parse('${ApiConfig.baseUrl}/paiements/tickets/');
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

        final liste = _extraireMaps(
          listeBrute,
        ).map(TicketPaiement.fromJson).toList();
        await _sauvegarderLocaux(liste);
        return liste;
      }
    } catch (_) {
      // Fallback cache local / démo
    }

    return _chargerLocaux();
  }

  Future<TicketPaiement> creerTicket({
    required UtilisateurSession session,
    required String patientNom,
    required String prestation,
    required int montantFcfa,
  }) async {
    if (montantFcfa <= 0) {
      throw Exception('Le montant doit être supérieur à 0 FCFA.');
    }

    final maintenant = DateTime.now();
    final suffixe = (maintenant.millisecondsSinceEpoch % 10000)
        .toString()
        .padLeft(4, '0');

    final nouveauTicket = TicketPaiement(
      id: 'tck-${maintenant.millisecondsSinceEpoch}',
      numeroTicket: 'TCK-${maintenant.year}-$suffixe',
      patientNom: patientNom.trim(),
      prestation: prestation.trim(),
      montantFcfa: montantFcfa,
      statut: 'EN_ATTENTE',
      synchronise: false,
    );

    final actuels = await _chargerLocaux();
    await _sauvegarderLocaux([nouveauTicket, ...actuels]);
    return nouveauTicket;
  }

  Future<TicketPaiement> encaisserTicket({
    required UtilisateurSession session,
    required TicketPaiement ticket,
    required String modePaiement,
    String? operateurMobile,
  }) async {
    final annee = DateTime.now().year;
    final seq = (DateTime.now().millisecondsSinceEpoch % 100000)
        .toString()
        .padLeft(5, '0');

    final reference = modePaiement == 'MOBILE_MONEY'
        ? 'MM-$annee-$seq'
        : 'REC-$annee-$seq';

    var synchronise = false;
    try {
      final uri = Uri.parse(
        '${ApiConfig.baseUrl}/paiements/tickets/${ticket.id}/encaisser/',
      );
      final reponse = await http
          .post(
            uri,
            headers: _headers(session),
            body: jsonEncode({
              'mode_paiement': modePaiement,
              if (operateurMobile != null) 'operateur_mobile': operateurMobile,
              'reference_paiement': reference,
            }),
          )
          .timeout(ApiConfig.timeout);

      if (reponse.statusCode == 200 || reponse.statusCode == 201) {
        synchronise = true;
      }
    } catch (_) {
      // Sauvegarde locale en cas d'indisponibilité réseau
    }

    final paye = ticket.copyWith(
      statut: 'PAYE',
      modePaiement: modePaiement,
      operateurMobile: modePaiement == 'MOBILE_MONEY' ? operateurMobile : null,
      referencePaiement: reference,
      synchronise: synchronise,
    );

    final actuels = await _chargerLocaux();
    final maj = actuels.map((t) => t.id == ticket.id ? paye : t).toList();
    await _sauvegarderLocaux(maj);
    return paye;
  }

  Future<List<TicketPaiement>> _chargerLocaux() async {
    final prefs = await SharedPreferences.getInstance();
    final brut = prefs.getString(_cleTicketsLocaux);
    if (brut == null || brut.isEmpty) {
      await _sauvegarderLocaux(_ticketsDemo);
      return List<TicketPaiement>.from(_ticketsDemo);
    }

    try {
      final decoded = jsonDecode(brut);
      return _extraireMaps(decoded).map(TicketPaiement.fromJson).toList();
    } catch (_) {
      return List<TicketPaiement>.from(_ticketsDemo);
    }
  }

  Future<void> _sauvegarderLocaux(List<TicketPaiement> liste) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(
      _cleTicketsLocaux,
      jsonEncode(liste.map((t) => t.toJson()).toList()),
    );
  }
}
