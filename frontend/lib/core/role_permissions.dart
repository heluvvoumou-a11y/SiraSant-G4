enum UserRole {
  admin,
  medecinChef,
  infirmier,
  sageFemme,
  receptionniste,
  caissier,
  gerantPharmacie,
  inconnu;

  static UserRole fromApi(String? raw) {
    switch ((raw ?? '').trim().toUpperCase()) {
      case 'ADMIN':
        return UserRole.admin;
      case 'MEDECIN_CHEF':
        return UserRole.medecinChef;
      case 'INFIRMIER':
        return UserRole.infirmier;
      case 'SAGE_FEMME':
        return UserRole.sageFemme;
      case 'RECEPTIONNISTE':
        return UserRole.receptionniste;
      case 'CAISSIER':
        return UserRole.caissier;
      case 'GERANT_PHARMACIE':
        return UserRole.gerantPharmacie;
      default:
        return UserRole.inconnu;
    }
  }
}

class RolePermissions {
  final UserRole role;
  const RolePermissions(this.role);

  bool get isAdmin => role == UserRole.admin;

  bool get canManageAccounts => isAdmin;

  bool get canViewStock =>
      isAdmin ||
      role == UserRole.gerantPharmacie ||
      role == UserRole.medecinChef ||
      role == UserRole.infirmier ||
      role == UserRole.sageFemme;

  bool get canEditStock => isAdmin || role == UserRole.gerantPharmacie;

  bool get canDeleteStock => isAdmin;
}
