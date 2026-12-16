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
    _futureStats = _dashboardService.chargerStatistiques(widget.session);
  }

  void _rafraichir() {
    setState(() {
      _futureStats = _dashboardService.chargerStatistiques(widget.session);
    });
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

    final Widget destination =
        module.ecranDestination ??
        ModuleEnConstructionScreen(
          titre: module.titre,
          description: module.sousTitre,
          icone: module.icone,
        );

    Navigator.of(context).push(MaterialPageRoute(builder: (_) => destination));
  }

  @override
  Widget build(BuildContext context) {
    final role = widget.session.role;

    return Scaffold(
      appBar: AppBar(
        title: const Text('SiraSanté — Tableau de bord'),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh),
            tooltip: 'Actualiser',
            onPressed: _rafraichir,
          ),
          IconButton(
            icon: const Icon(Icons.logout),
            tooltip: 'Déconnexion',
            onPressed: widget.onDeconnexion,
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () async => _rafraichir(),
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            _buildBanniereProfil(role),
            const SizedBox(height: 16),
            const Text(
              'Indicateurs du centre',
              style: TextStyle(fontSize: 17, fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 10),
            FutureBuilder<DashboardStats>(
              future: _futureStats,
              builder: (context, snapshot) {
                final stats = snapshot.data ?? DashboardStats.demo();
                return _buildGrilleIndicateurs(stats);
              },
            ),
            const SizedBox(height: 22),
            const Text(
              'Modules de l\'application',
              style: TextStyle(fontSize: 17, fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 10),
            _buildGrilleModules(role),
          ],
        ),
      ),
    );
  }

  Widget _buildBanniereProfil(RoleUtilisateur role) {
    return Card(
      color: SiraSanteTheme.primaire,
      child: Padding(
        padding: const EdgeInsets.all(18),
        child: Row(
          children: [
            const CircleAvatar(
              radius: 26,
              backgroundColor: Colors.white24,
              child: Icon(Icons.person, color: Colors.white, size: 30),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Bienvenue, ${widget.session.nomComplet}',
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 18,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 10,
                      vertical: 3,
                    ),
                    decoration: BoxDecoration(
                      color: Colors.white.withValues(alpha: 0.2),
                      borderRadius: BorderRadius.circular(20),
                    ),
                    child: Text(
                      role.libelle,
                      style: const TextStyle(
                        color: Colors.white,
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildGrilleIndicateurs(DashboardStats stats) {
    final indicateurs = [
      _ItemIndicateur(
        titre: 'Patients',
        valeur: '${stats.totalPatients}',
        icone: Icons.people_alt,
        couleur: SiraSanteTheme.primaire,
      ),
      _ItemIndicateur(
        titre: 'Consultations (jour)',
        valeur: '${stats.consultationsJour}',
        icone: Icons.medical_services,
        couleur: SiraSanteTheme.secondaire,
      ),
      _ItemIndicateur(
        titre: 'Tickets en attente',
        valeur: '${stats.ticketsEnAttente}',
        icone: Icons.receipt_long,
        couleur: Colors.orange.shade800,
      ),
      _ItemIndicateur(
        titre: 'Alertes stock',
        valeur: '${stats.medicamentsEnAlerte}',
        icone: Icons.warning_amber_rounded,
        couleur: stats.medicamentsEnAlerte > 0
            ? SiraSanteTheme.alerte
            : SiraSanteTheme.succes,
      ),
    ];

    return GridView.builder(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      itemCount: indicateurs.length,
      gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
        crossAxisCount: 2,
        crossAxisSpacing: 10,
        mainAxisSpacing: 10,
        childAspectRatio: 1.55,
      ),
      itemBuilder: (context, index) {
        final item = indicateurs[index];
        return Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Icon(item.icone, color: item.couleur, size: 26),
                Text(
                  item.valeur,
                  style: TextStyle(
                    fontSize: 22,
                    fontWeight: FontWeight.bold,
                    color: item.couleur,
                  ),
                ),
                Text(
                  item.titre,
                  style: const TextStyle(fontSize: 12, color: Colors.black87),
                ),
              ],
            ),
          ),
        );
      },
    );
  }

  Widget _buildGrilleModules(RoleUtilisateur role) {
    final modules = [
      _ItemModule(
        titre: 'Patients',
        sousTitre: 'Dossiers, recherche et accueil',
        icone: Icons.folder_shared,
        couleur: SiraSanteTheme.primaire,
        autorise: true,
        ecranDestination: PatientsScreen(session: widget.session),
      ),
      _ItemModule(
        titre: 'Consultations',
        sousTitre: 'Visites et actes médicaux',
        icone: Icons.medical_services_outlined,
        couleur: SiraSanteTheme.secondaire,
        autorise: role.peutConsulter,
        ecranDestination: ConsultationsScreen(session: widget.session),
      ),
      _ItemModule(
        titre: 'Paiements',
        sousTitre: 'Tickets, espèces & Mobile Money',
        icone: Icons.payments,
        couleur: Colors.teal.shade800,
        autorise: role.peutEncaisser,
        ecranDestination: PaiementsScreen(session: widget.session),
      ),
      _ItemModule(
        titre: 'Stock médicaments',
        sousTitre: 'Entrées, sorties et alertes',
        icone: Icons.medication,
        couleur: Colors.indigo.shade700,
        autorise: role.peutGererStock,
        ecranDestination: StockScreen(session: widget.session),
      ),
    ];

    return Column(
      children: modules
          .map(
            (mod) => Card(
              margin: const EdgeInsets.only(bottom: 10),
              child: ListTile(
                leading: CircleAvatar(
                  backgroundColor: mod.autorise
                      ? mod.couleur.withValues(alpha: 0.12)
                      : Colors.grey.shade200,
                  child: Icon(
                    mod.icone,
                    color: mod.autorise ? mod.couleur : Colors.grey,
                  ),
                ),
                title: Text(
                  mod.titre,
                  style: TextStyle(
                    fontWeight: FontWeight.bold,
                    color: mod.autorise ? Colors.black87 : Colors.grey,
                  ),
                ),
                subtitle: Text(
                  mod.autorise ? mod.sousTitre : 'Réservé aux rôles habilités',
                ),
                trailing: Icon(
                  mod.autorise ? Icons.chevron_right : Icons.lock_outline,
                  color: mod.autorise ? mod.couleur : Colors.grey,
                ),
                onTap: () => _ouvrirModule(mod),
              ),
            ),
          )
          .toList(),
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
