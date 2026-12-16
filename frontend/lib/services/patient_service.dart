import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import '../core/api_config.dart';
import '../models/patient.dart';
import '../models/utilisateur.dart';

class PatientService {
  static const String _clePatientsLocaux = 'sirasante_patients_locaux';

  static final List<Patient> _patientsDemo = [
    const Patient(
      id: '1',
      matricule: 'PAT-2026-001',
      nom: 'Diallo',
      prenom: 'Aminata',
      telephone: '+223 70 11 22 33',
      sexe: 'F',
      adresse: 'Hamdallaye ACI',
      dateNaissance: '1994-05-12',
      groupage: 'O+',
    ),
    const Patient(
      id: '2',
      matricule: 'PAT-2026-002',
      nom: 'Traoré',
      prenom: 'Moussa',
      telephone: '+223 66 44 55 66',
      sexe: 'M',
      adresse: 'Baco Djicoroni',
      dateNaissance: '1988-11-23',
      groupage: 'A+',
    ),
    const Patient(
      id: '3',
      matricule: 'PAT-2026-003',
      nom: 'Coulibaly',
      prenom: 'Fatoumata',
      telephone: '+223 76 88 99 00',
      sexe: 'F',
      adresse: 'Kalaban Coura',
      dateNaissance: '2001-02-18',
      groupage: 'B+',
    ),
  ];

  Map<String, String> _headers(UtilisateurSession session) {
    return {
      'Content-Type': 'application/json',
      if (session.token != null && !session.token!.startsWith('local-session-'))
        'Authorization': 'Bearer ${session.token}',
    };
  }

  Future<List<Patient>> chargerPatients(UtilisateurSession session) async {
    try {
      final uri = Uri.parse('${ApiConfig.baseUrl}/patients/');
      final reponse = await http
          .get(uri, headers: _headers(session))
          .timeout(ApiConfig.timeout);

      if (reponse.statusCode == 200) {
        final decoded = jsonDecode(reponse.body);
        final listeBrute = decoded is List
            ? decoded
            : (decoded is Map<String, dynamic> && decoded['results'] is List
                  ? decoded['results'] as List
                  : <dynamic>[]);

        final patients = listeBrute
            .whereType<Map<String, dynamic>>()
            .map(Patient.fromJson)
            .toList();

        await _sauvegarderLocaux(patients);
        return patients;
      }
    } catch (_) {
      // Repli sur le cache local / données démo
    }

    return _chargerLocaux();
  }

  Future<Patient> creerPatient({
    required UtilisateurSession session,
    required String nom,
    required String prenom,
    required String telephone,
    required String sexe,
    required String adresse,
    String? dateNaissance,
    String? groupage,
  }) async {
    final maintenant = DateTime.now().millisecondsSinceEpoch;
    final nouveauLocal = Patient(
      id: 'loc-$maintenant',
      matricule:
          'PAT-${DateTime.now().year}-${(maintenant % 10000).toString().padLeft(4, '0')}',
      nom: nom.trim(),
      prenom: prenom.trim(),
      telephone: telephone.trim(),
      sexe: sexe,
      adresse: adresse.trim(),
      dateNaissance: dateNaissance?.trim(),
      groupage: groupage?.trim(),
      synchronise: false,
    );

    try {
      final uri = Uri.parse('${ApiConfig.baseUrl}/patients/');
      final reponse = await http
          .post(
            uri,
            headers: _headers(session),
            body: jsonEncode(nouveauLocal.toJson()),
          )
          .timeout(ApiConfig.timeout);

      if (reponse.statusCode == 200 || reponse.statusCode == 201) {
        final data = jsonDecode(reponse.body);
        final patientServeur = data is Map<String, dynamic>
            ? Patient.fromJson({...data, 'synchronise': true})
            : nouveauLocal;
        await _ajouterAuCache(patientServeur);
        return patientServeur;
      }
    } catch (_) {
      // Sauvegarde locale si le serveur n'est pas joignable
    }

    await _ajouterAuCache(nouveauLocal);
    return nouveauLocal;
  }

  Future<List<Patient>> _chargerLocaux() async {
    final prefs = await SharedPreferences.getInstance();
    final brut = prefs.getString(_clePatientsLocaux);
    if (brut == null || brut.isEmpty) {
      await _sauvegarderLocaux(_patientsDemo);
      return List<Patient>.from(_patientsDemo);
    }

    try {
      final decoded = jsonDecode(brut) as List<dynamic>;
      return decoded
          .whereType<Map<String, dynamic>>()
          .map(Patient.fromJson)
          .toList();
    } catch (_) {
      return List<Patient>.from(_patientsDemo);
    }
  }

  Future<void> _sauvegarderLocaux(List<Patient> patients) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(
      _clePatientsLocaux,
      jsonEncode(patients.map((p) => p.toJson()).toList()),
    );
  }

  Future<void> _ajouterAuCache(Patient patient) async {
    final actuels = await _chargerLocaux();
    await _sauvegarderLocaux([patient, ...actuels]);
  }
}
