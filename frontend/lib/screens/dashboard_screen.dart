import 'package:flutter/material.dart';

import '../core/theme.dart';
import '../models/dashboard_stats.dart';
import '../models/utilisateur.dart';
import '../services/dashboard_service.dart';
import 'consultations_screen.dart';
import 'module_placeholder_screen.dart';
import 'paiements_screen.dart';
import 'patients_screen.dart';
import 'stock_screen.dart';

class DashboardScreen extends StatefulWidget {
  final UtilisateurSession session;
  final VoidCallback onDeconnexion;

  const DashboardScreen({
    super.key,
    required this.session,
    required this.onDeconnexion,
  });

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  final DashboardService _dashboardService = DashboardService();
  late Future<DashboardStats> _futureStats;

  @override
  void initState() {
    super.initState();
    _chargerStatistiques();
  }

  void _chargerStatistiques() {
    _futureStats = _dashboardService.chargerStatistiques(widget.session);
  }

  Future<void> _rafraichir() async {
    setState(_chargerStatistiques);

    try {
      await _futureStats;
    } catch (_) {}
  }

  void _ouvrirModule(_ItemModule module) {
    if (!module.autorise) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          backgroundColor: SiraSanteTheme.alerte,
          content: Text(
            'Accès non autorisé pour le rôle ${widget.session.role.libelle}.',
          ),
        ),
      );
      return;
    }

    final destination = module.ecranDestination ??
        ModuleEnConstructionScreen(
          titre: module.titre,
          description: module.sousTitre,
          icone: module.icone,
        );

    Navigator.of(context).push(
      MaterialPageRoute(builder: (_) => destination),
    );
  }

  @override
  Widget build(BuildContext context) {
    final role = widget.session.role;

    return Scaffold(
      appBar: AppBar(
        title: const Text(
          'SiraSanté',
          style: TextStyle(fontWeight: FontWeight.bold),
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh_rounded),
            tooltip: 'Actualiser',
            onPressed: _rafraichir,
          ),
          IconButton(
            icon: const Icon(Icons.logout_rounded),
            tooltip: 'Déconnexion',
            onPressed: widget.onDeconnexion,
          ),
          const SizedBox(width: 8),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _rafraichir,
        child: LayoutBuilder(
          builder: (context, constraints) {
            final largeur = constraints.maxWidth;
            final colonnesIndicateurs =
                largeur >= 1100 ? 3 : largeur >= 650 ? 3 : 2;
            final colonnesModules =
                largeur >= 1100 ? 4 : largeur >= 650 ? 3 : 2;

            return ListView(
              padding: const EdgeInsets.symmetric(
                horizontal: 20,
                vertical: 18,
              ),
              children: [
                Center(
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 1250),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        _buildBanniereProfil(role),
                        const SizedBox(height: 24),
                        _buildTitreSection(
                          'Indicateurs du centre',
                          'Activité et statistiques du jour',
                          Icons.analytics_rounded,
                        ),
                        const SizedBox(height: 12),
                        FutureBuilder<DashboardStats>(
                          future: _futureStats,
                          builder: (context, snapshot) {
                            if (snapshot.connectionState ==
                                ConnectionState.waiting) {
                              return const Padding(
                                padding: EdgeInsets.all(25),
                                child: Center(
                                  child: CircularProgressIndicator(),
                                ),
                              );
                            }

                            if (snapshot.hasError) {
                              return Card(
                                child: Padding(
                                  padding: const EdgeInsets.all(16),
                                  child: Column(
                                    children: [
                                      const Icon(
                                        Icons.cloud_off_rounded,
                                        color: Colors.orange,
                                        size: 30,
                                      ),
                                      const SizedBox(height: 8),
                                      const Text(
                                        'Impossible de charger les statistiques.',
                                        textAlign: TextAlign.center,
                                      ),
                                      TextButton.icon(
                                        onPressed: _rafraichir,
                                        icon: const Icon(Icons.refresh_rounded),
                                        label: const Text('Réessayer'),
                                      ),
                                    ],
                                  ),
                                ),
                              );
                            }

                            if (!snapshot.hasData) {
                              return const Text(
                                'Aucune statistique disponible.',
                              );
                            }

                            return _buildGrilleIndicateurs(
                              snapshot.data!,
                              colonnesIndicateurs,
                            );
                          },
                        ),
                        const SizedBox(height: 28),
                        _buildTitreSection(
                          'Modules de l’application',
                          'Accès rapide aux fonctionnalités',
                          Icons.grid_view_rounded,
                        ),
                        const SizedBox(height: 12),
                        _buildGrilleModules(role, colonnesModules),
                        const SizedBox(height: 20),
                      ],
                    ),
                  ),
                ),
              ],
            );
          },
        ),
      ),
    );
  }

  Widget _buildTitreSection(
    String titre,
    String sousTitre,
    IconData icone,
  ) {
    return Row(
      children: [
        Container(
          width: 36,
          height: 36,
          decoration: BoxDecoration(
            color: SiraSanteTheme.primaire.withValues(alpha: 0.10),
            borderRadius: BorderRadius.circular(11),
          ),
          child: Icon(
            icone,
            color: SiraSanteTheme.primaire,
            size: 21,
          ),
        ),
        const SizedBox(width: 10),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                titre,
                style: const TextStyle(
                  fontSize: 17,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 2),
              Text(
                sousTitre,
                style: TextStyle(
                  fontSize: 12,
                  color: Colors.grey.shade600,
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildBanniereProfil(RoleUtilisateur role) {
    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: 18,
        vertical: 15,
      ),
      decoration: BoxDecoration(
        color: SiraSanteTheme.primaire,
        borderRadius: BorderRadius.circular(14),
      ),
      child: Row(
        children: [
          const CircleAvatar(
            radius: 23,
            backgroundColor: Colors.white24,
            child: Icon(
              Icons.person_rounded,
              color: Colors.white,
              size: 25,
            ),
          ),
          const SizedBox(width: 13),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Bienvenue, ${widget.session.nomComplet}',
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(height: 5),
                Text(
                  role.libelle,
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 12,
                  ),
                ),
              ],
            ),
          ),
          const Icon(
            Icons.medical_services_rounded,
            color: Colors.white70,
            size: 27,
          ),
        ],
      ),
    );
  }

  Widget _buildGrilleIndicateurs(
    DashboardStats stats,
    int colonnes,
  ) {
    final indicateurs = [
      _ItemIndicateur(
        titre: 'Patients reçus',
        valeur: '${stats.patientsRecusJour}',
        icone: Icons.groups_rounded,
        couleur: SiraSanteTheme.primaire,
      ),
      _ItemIndicateur(
        titre: 'Consultations',
        valeur: '${stats.consultationsJour}',
        icone: Icons.medical_information_rounded,
        couleur: SiraSanteTheme.secondaire,
      ),
      _ItemIndicateur(
        titre: 'Tickets en attente',
        valeur: _afficherValeur(stats.ticketsEnAttente),
        icone: Icons.confirmation_number_rounded,
        couleur: Colors.orange.shade800,
      ),
      _ItemIndicateur(
        titre: 'Recettes espèces',
        valeur: stats.recettesJourFcfa == null
            ? 'Non autorisé'
            : '${stats.recettesJourFcfa} FCFA',
        icone: Icons.account_balance_wallet_rounded,
        couleur: Colors.teal.shade800,
      ),
      _ItemIndicateur(
        titre: 'Alertes stock',
        valeur: _afficherValeur(stats.medicamentsEnAlerte),
        icone: Icons.warning_rounded,
        couleur: stats.medicamentsEnAlerte == null
            ? Colors.grey
            : stats.medicamentsEnAlerte! > 0
                ? SiraSanteTheme.alerte
                : SiraSanteTheme.succes,
      ),
      _ItemIndicateur(
        titre: 'Mouvements stock',
        valeur: _afficherValeur(stats.mouvementsStockJour),
        icone: Icons.inventory_2_rounded,
        couleur: Colors.indigo.shade700,
      ),
    ];

    return GridView.builder(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      itemCount: indicateurs.length,
      gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
        crossAxisCount: colonnes,
        crossAxisSpacing: 12,
        mainAxisSpacing: 12,
        mainAxisExtent: 112,
      ),
      itemBuilder: (context, index) {
        final item = indicateurs[index];

        return Container(
          padding: const EdgeInsets.all(13),
          decoration: BoxDecoration(
            color: Theme.of(context).cardColor,
            borderRadius: BorderRadius.circular(13),
            border: Border.all(
              color: Colors.grey.withValues(alpha: 0.15),
            ),
          ),
          child: Row(
            children: [
              Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                    colors: [
                      item.couleur,
                      item.couleur.withValues(alpha: 0.72),
                    ],
                  ),
                  borderRadius: BorderRadius.circular(12),
                  boxShadow: [
                    BoxShadow(
                      color: item.couleur.withValues(alpha: 0.20),
                      blurRadius: 7,
                      offset: const Offset(0, 3),
                    ),
                  ],
                ),
                child: Icon(
                  item.icone,
                  color: Colors.white,
                  size: 23,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      item.valeur,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(
                        fontSize: 17,
                        fontWeight: FontWeight.bold,
                        color: item.couleur,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      item.titre,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(
                        fontSize: 11,
                        color: Colors.grey.shade700,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        );
      },
    );
  }

  String _afficherValeur(int? valeur) {
    return valeur == null ? 'Non autorisé' : '$valeur';
  }

  Widget _buildGrilleModules(
    RoleUtilisateur role,
    int colonnes,
  ) {
    final modules = [
      _ItemModule(
        titre: 'Patients',
        sousTitre: 'Dossiers et accueil',
        icone: Icons.folder_shared_rounded,
        couleur: SiraSanteTheme.primaire,
        autorise: true,
        ecranDestination: PatientsScreen(session: widget.session),
      ),
      _ItemModule(
        titre: 'Consultations',
        sousTitre: 'Visites et actes médicaux',
        icone: Icons.medical_information_rounded,
        couleur: SiraSanteTheme.secondaire,
        autorise: role.peutConsulter,
        ecranDestination: ConsultationsScreen(session: widget.session),
      ),
      _ItemModule(
        titre: 'Paiements',
        sousTitre: 'Tickets et espèces',
        icone: Icons.payments_rounded,
        couleur: Colors.teal.shade800,
        autorise: role.peutEncaisser,
        ecranDestination: PaiementsScreen(session: widget.session),
      ),
      _ItemModule(
        titre: 'Stock médicaments',
        sousTitre: 'Entrées, sorties et alertes',
        icone: Icons.medication_rounded,
        couleur: Colors.indigo.shade700,
        autorise: role.peutGererStock,
        ecranDestination: StockScreen(session: widget.session),
      ),
    ];

    return GridView.builder(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      itemCount: modules.length,
      gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
        crossAxisCount: colonnes,
        crossAxisSpacing: 12,
        mainAxisSpacing: 12,
        mainAxisExtent: 112,
      ),
      itemBuilder: (context, index) {
        final module = modules[index];

        return Material(
          color: Theme.of(context).cardColor,
          borderRadius: BorderRadius.circular(13),
          child: InkWell(
            borderRadius: BorderRadius.circular(13),
            onTap: () => _ouvrirModule(module),
            child: Container(
              padding: const EdgeInsets.all(13),
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(13),
                border: Border.all(
                  color: Colors.grey.withValues(alpha: 0.15),
                ),
              ),
              child: Row(
                children: [
                  Container(
                    width: 44,
                    height: 44,
                    decoration: BoxDecoration(
                      gradient: module.autorise
                          ? LinearGradient(
                              begin: Alignment.topLeft,
                              end: Alignment.bottomRight,
                              colors: [
                                module.couleur,
                                module.couleur.withValues(alpha: 0.72),
                              ],
                            )
                          : null,
                      color: module.autorise
                          ? null
                          : Colors.grey.shade200,
                      borderRadius: BorderRadius.circular(13),
                      boxShadow: module.autorise
                          ? [
                              BoxShadow(
                                color: module.couleur.withValues(alpha: 0.18),
                                blurRadius: 7,
                                offset: const Offset(0, 3),
                              ),
                            ]
                          : [],
                    ),
                    child: Icon(
                      module.icone,
                      color: module.autorise
                          ? Colors.white
                          : Colors.grey,
                      size: 24,
                    ),
                  ),
                  const SizedBox(width: 11),
                  Expanded(
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          module.titre,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.bold,
                            color: module.autorise
                                ? null
                                : Colors.grey,
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          module.autorise
                              ? module.sousTitre
                              : 'Accès réservé',
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            fontSize: 10,
                            color: Colors.grey.shade600,
                          ),
                        ),
                      ],
                    ),
                  ),
                  Icon(
                    module.autorise
                        ? Icons.arrow_forward_ios_rounded
                        : Icons.lock_outline_rounded,
                    size: 14,
                    color: module.autorise
                        ? module.couleur
                        : Colors.grey,
                  ),
                ],
              ),
            ),
          ),
        );
      },
    );
  }
}

class _ItemIndicateur {
  final String titre;
  final String valeur;
  final IconData icone;
  final Color couleur;

  const _ItemIndicateur({
    required this.titre,
    required this.valeur,
    required this.icone,
    required this.couleur,
  });
}

class _ItemModule {
  final String titre;
  final String sousTitre;
  final IconData icone;
  final Color couleur;
  final bool autorise;
  final Widget? ecranDestination;

  const _ItemModule({
    required this.titre,
    required this.sousTitre,
    required this.icone,
    required this.couleur,
    required this.autorise,
    this.ecranDestination,
  });
}