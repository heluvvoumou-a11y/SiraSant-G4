import 'package:flutter/material.dart';
import '../core/theme.dart';
import '../models/utilisateur.dart';
import '../services/auth_service.dart';

class LoginScreen extends StatefulWidget {
  final ValueChanged<UtilisateurSession> onConnexionReussie;

  const LoginScreen({
    super.key,
    required this.onConnexionReussie,
  });

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _identifiantController = TextEditingController();
  final _motDePasseController = TextEditingController();
  final _authService = AuthService();

  RoleUtilisateur _roleSelectionne = RoleUtilisateur.medecinChef;
  bool _masquerMotDePasse = true;
  bool _modeDemoHorsLigne = true;
  bool _chargement = false;
  String? _messageErreur;

  @override
  void dispose() {
    _identifiantController.dispose();
    _motDePasseController.dispose();
    super.dispose();
  }

  Future<void> _soumettre() async {
    if (!_formKey.currentState!.validate()) return;

    setState(() {
      _chargement = true;
      _messageErreur = null;
    });

    try {
      final session = await _authService.connecter(
        identifiant: _identifiantController.text,
        motDePasse: _motDePasseController.text,
        roleSecours: _roleSelectionne,
        modeDemoHorsLigne: _modeDemoHorsLigne,
      );
      if (!mounted) return;
      widget.onConnexionReussie(session);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _messageErreur = e.toString().replaceFirst('Exception: ', '');
      });
    } finally {
      if (mounted) {
        setState(() {
          _chargement = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 440),
              child: Card(
                child: Padding(
                  padding: const EdgeInsets.all(24),
                  child: Form(
                    key: _formKey,
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        const Icon(
                          Icons.local_hospital,
                          size: 56,
                          color: SiraSanteTheme.primaire,
                        ),
                        const SizedBox(height: 12),
                        const Text(
                          'SiraSanté',
                          textAlign: TextAlign.center,
                          style: TextStyle(
                            fontSize: 24,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                        const SizedBox(height: 4),
                        const Text(
                          'Connexion à l\'espace personnel de santé',
                          textAlign: TextAlign.center,
                          style: TextStyle(color: Colors.black54),
                        ),
                        const SizedBox(height: 24),
                        if (_messageErreur != null) ...[
                          Container(
                            padding: const EdgeInsets.all(12),
                            decoration: BoxDecoration(
                              color: SiraSanteTheme.alerte.withValues(alpha: 0.1),
                              borderRadius: BorderRadius.circular(8),
                              border: Border.all(color: SiraSanteTheme.alerte),
                            ),
                            child: Text(
                              _messageErreur!,
                              style: const TextStyle(color: SiraSanteTheme.alerte),
                            ),
                          ),
                          const SizedBox(height: 16),
                        ],
                        TextFormField(
                          controller: _identifiantController,
                          decoration: const InputDecoration(
                            labelText: 'Identifiant / Nom d\'utilisateur',
                            prefixIcon: Icon(Icons.person_outline),
                          ),
                          validator: (valeur) {
                            if (valeur == null || valeur.trim().isEmpty) {
                              return 'Veuillez saisir votre identifiant.';
                            }
                            return null;
                          },
                        ),
                        const SizedBox(height: 16),
                        TextFormField(
                          controller: _motDePasseController,
                          obscureText: _masquerMotDePasse,
                          decoration: InputDecoration(
                            labelText: 'Mot de passe',
                            prefixIcon: const Icon(Icons.lock_outline),
                            suffixIcon: IconButton(
                              icon: Icon(
                                _masquerMotDePasse
                                    ? Icons.visibility
                                    : Icons.visibility_off,
                              ),
                              onPressed: () {
                                setState(() {
                                  _masquerMotDePasse = !_masquerMotDePasse;
                                });
                              },
                            ),
                          ),
                          validator: (valeur) {
                            if (!_modeDemoHorsLigne &&
                                (valeur == null || valeur.isEmpty)) {
                              return 'Veuillez saisir votre mot de passe.';
                            }
                            return null;
                          },
                        ),
                        const SizedBox(height: 16),
                        DropdownButtonFormField<RoleUtilisateur>(
                          initialValue: _roleSelectionne,
                          decoration: const InputDecoration(
                            labelText: 'Rôle / Profil',
                            prefixIcon: Icon(Icons.badge_outlined),
                          ),
                          items: RoleUtilisateur.values
                              .map(
                                (role) => DropdownMenuItem(
                                  value: role,
                                  child: Text(role.libelle),
                                ),
                              )
                              .toList(),
                          onChanged: (role) {
                            if (role != null) {
                              setState(() {
                                _roleSelectionne = role;
                              });
                            }
                          },
                        ),
                        const SizedBox(height: 12),
                        SwitchListTile(
                          contentPadding: EdgeInsets.zero,
                          title: const Text('Mode démo / repli local'),
                          subtitle: const Text(
                            'Active l\'accès rapide si l\'API DRF n\'est pas démarrée',
                          ),
                          value: _modeDemoHorsLigne,
                          onChanged: (val) {
                            setState(() {
                              _modeDemoHorsLigne = val;
                            });
                          },
                        ),
                        const SizedBox(height: 16),
                        SizedBox(
                          height: 48,
                          child: FilledButton(
                            onPressed: _chargement ? null : _soumettre,
                            child: _chargement
                                ? const SizedBox(
                                    width: 22,
                                    height: 22,
                                    child: CircularProgressIndicator(
                                      strokeWidth: 2,
                                      color: Colors.white,
                                    ),
                                  )
                                : const Text('Se connecter'),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}