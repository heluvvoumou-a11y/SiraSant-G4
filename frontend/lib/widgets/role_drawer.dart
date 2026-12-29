import 'package:flutter/material.dart';
import '../core/role_permissions.dart';

class RoleDrawer extends StatelessWidget {
  final String roleApiValue;
  final VoidCallback onOpenDashboard;
  final VoidCallback onOpenStock;
  final VoidCallback onOpenAccounts;
  final VoidCallback onLogout;

  const RoleDrawer({
    super.key,
    required this.roleApiValue,
    required this.onOpenDashboard,
    required this.onOpenStock,
    required this.onOpenAccounts,
    required this.onLogout,
  });

  @override
  Widget build(BuildContext context) {
    final perms = RolePermissions(UserRole.fromApi(roleApiValue));

    return Drawer(
      child: ListView(
        children: [
          DrawerHeader(
            child: Text('Rôle : ${perms.role.name}'),
          ),
          ListTile(
            leading: const Icon(Icons.dashboard),
            title: const Text('Tableau de bord'),
            onTap: onOpenDashboard,
          ),
          if (perms.canViewStock)
            ListTile(
              leading: const Icon(Icons.medication),
              title: const Text('Stock pharmacie'),
              onTap: onOpenStock,
            ),
          if (perms.canManageAccounts)
            ListTile(
              leading: const Icon(Icons.admin_panel_settings),
              title: const Text('Comptes et rôles'),
              onTap: onOpenAccounts,
            ),
          const Divider(),
          ListTile(
            leading: const Icon(Icons.logout),
            title: const Text('Déconnexion'),
            onTap: onLogout,
          ),
        ],
      ),
    );
  }
}
