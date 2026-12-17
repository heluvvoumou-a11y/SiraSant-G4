import 'dart:convert';

import 'package:http/http.dart' as http;

import '../core/api_config.dart';
import '../models/paiement.dart';
import '../models/utilisateur.dart';

class PaiementService {
  Map<String, String> _headers(UtilisateurSession session) {
    final token = session.token;

    if (token == null ||
        token.isEmpty ||
        token.startsWith('local-session-')) {
      throw Exception(
        'Session invalide. Veuillez vous reconnecter.',
      );
    }

    return {
      'Content-Type': 'application/json',
      'Authorization': 'Token $token',
    };
  }

  String _url(String chemin) {
    final base = ApiConfig.baseUrl.replaceAll(RegExp(r'/$'), '');
    return '$base$chemin';
  }

  dynamic _decoder(http.Response response) {
    dynamic data;

    try {
      data = jsonDecode(response.body);
    } catch (_) {
      data = response.body;
    }

    if (response.statusCode < 200 ||
        response.statusCode >= 300) {
      String message;

      if (data is Map<String, dynamic>) {
        message = data.entries.map((entry) {
          return '${entry.key}: ${entry.value}';
        }).join('\n');
      } else {
        message = data.toString();
      }

      throw Exception(
        message.isEmpty
            ? 'Erreur serveur (${response.statusCode}).'
            : message,
      );
    }

    return data;
  }

  Future<List<TicketPaiement>> chargerTickets(
    UtilisateurSession session,
  ) async {
    final response = await http
        .get(
          Uri.parse(_url('/paiements/tickets/')),
          headers: _headers(session),
        )
        .timeout(ApiConfig.timeout);

    final data = _decoder(response);

    if (data is! List) {
      throw Exception('Format de tickets invalide.');
    }

    return data
        .whereType<Map<String, dynamic>>()
        .map((json) {
          return TicketPaiement.fromJson({
            ...json,
            'montant': json['montant_fcfa'],
            'reference_paiement':
                json['reference_recu'] ??
                json['reference_transaction'],
          });
        })
        .toList();
  }

  Future<Map<String, dynamic>> chargerOptions(
    UtilisateurSession session,
  ) async {
    final response = await http
        .get(
          Uri.parse(_url('/paiements/options/')),
          headers: _headers(session),
        )
        .timeout(ApiConfig.timeout);

    final data = _decoder(response);

    if (data is! Map<String, dynamic>) {
      throw Exception('Format des options invalide.');
    }

    return data;
  }

  Future<TicketPaiement> creerTicket({
    required UtilisateurSession session,
    required int patientId,
    required int visiteId,
    required int prestationId,
  }) async {
    final response = await http
        .post(
          Uri.parse(_url('/paiements/tickets/')),
          headers: _headers(session),
          body: jsonEncode({
            'patient': patientId,
            'visite': visiteId,
            'prestation': prestationId,
          }),
        )
        .timeout(ApiConfig.timeout);

    final data = _decoder(response);

    if (data is! Map<String, dynamic>) {
      throw Exception('Réponse de création de ticket invalide.');
    }

    return TicketPaiement.fromJson({
      ...data,
      'montant': data['montant_fcfa'],
    });
  }

  Future<TicketPaiement> encaisserTicket({
    required UtilisateurSession session,
    required TicketPaiement ticket,
    required String modePaiement,
    String? operateurMobile,
    String? telephonePayeur,
  }) async {
    final datePaiement = DateTime.now().toIso8601String();

    final donnees = <String, dynamic>{
      'mode_paiement': modePaiement,
      'montant_paye': ticket.montantFcfa.toString(),
      'date_paiement': datePaiement,
    };

    if (modePaiement == 'MOBILE_MONEY') {
      donnees['operateur_mobile_money'] = operateurMobile;
      donnees['telephone_payeur'] = telephonePayeur;
      donnees['statut_transaction'] = 'CONFIRME';
    }

    final response = await http
        .post(
          Uri.parse(
            _url('/paiements/tickets/${ticket.id}/payer/'),
          ),
          headers: _headers(session),
          body: jsonEncode(donnees),
        )
        .timeout(ApiConfig.timeout);

    final data = _decoder(response);

    if (data is! Map<String, dynamic> ||
        data['ticket'] is! Map<String, dynamic>) {
      throw Exception('Réponse de paiement invalide.');
    }

    final ticketJson =
        data['ticket'] as Map<String, dynamic>;

    return TicketPaiement.fromJson({
      ...ticketJson,
      'montant': ticketJson['montant_fcfa'],
      'reference_paiement':
          data['reference_recu'] ??
          data['reference_transaction'],
    });
  }
}