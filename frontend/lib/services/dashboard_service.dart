import 'dart:convert';

import 'package:http/http.dart' as http;

import '../core/api_config.dart';
import '../models/dashboard_stats.dart';
import '../models/utilisateur.dart';

class DashboardService {
  Future<DashboardStats> chargerStatistiques(
    UtilisateurSession session,
  ) async {
    final uri = Uri.parse('${ApiConfig.baseUrl}/dashboard/');

    final headers = <String, String>{
      'Content-Type': 'application/json',
      if (session.token != null &&
          !session.token!.startsWith('local-session-'))
        'Authorization': 'Token ${session.token}',
    };

    final reponse = await http
        .get(uri, headers: headers)
        .timeout(ApiConfig.timeout);

    if (reponse.statusCode == 200) {
      final data = jsonDecode(reponse.body);

      if (data is Map<String, dynamic>) {
        return DashboardStats.fromJson(data);
      }

      throw Exception('Réponse du tableau de bord invalide.');
    }

    if (reponse.statusCode == 401) {
      throw Exception('Session expirée. Veuillez vous reconnecter.');
    }

    if (reponse.statusCode == 403) {
      throw Exception('Accès au tableau de bord refusé.');
    }

    throw Exception(
      'Erreur du serveur : ${reponse.statusCode}',
    );
  }
}