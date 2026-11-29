/// Authenticated lighthouse administrator identity.
class AdminAccount {
  const AdminAccount({
    required this.username,
    required this.displayName,
    required this.assignedStation,
    required this.role,
  });

  final String username;
  final String displayName;
  final String assignedStation;
  final String role;

  bool get isAuthorizedAdmin => role.toLowerCase() == 'admin';
}

class AuthResult {
  const AuthResult._({
    required this.success,
    this.account,
    this.errorMessage,
  });

  factory AuthResult.authenticated(AdminAccount account) {
    return AuthResult._(success: true, account: account);
  }

  factory AuthResult.denied(String message) {
    return AuthResult._(success: false, errorMessage: message);
  }

  final bool success;
  final AdminAccount? account;
  final String? errorMessage;
}

/// Abstract authentication service interface so local demo authentication can be
/// seamlessly replaced by CycloSafe backend JWT or ESP32 mTLS authentication.
abstract class AdminAuthService {
  Future<AuthResult> authenticate({
    required String username,
    required String password,
  });
}

/// Local demonstration authenticator granting access strictly to authorized admins.
class DemoAdminAuthService implements AdminAuthService {
  static const Map<String, ({String password, AdminAccount account})> _admins = {
    'admin': (
      password: 'Lighthouse@2026',
      account: AdminAccount(
        username: 'admin',
        displayName: 'Chief Lighthouse Administrator',
        assignedStation: 'Bay Beacon Station #01 (Demo)',
        role: 'admin',
      ),
    ),
    'keeper': (
      password: 'Coast@2026',
      account: AdminAccount(
        username: 'keeper',
        displayName: 'Harbor Signal Officer',
        assignedStation: 'East Breakwater Tower (Demo)',
        role: 'admin',
      ),
    ),
  };

  @override
  Future<AuthResult> authenticate({
    required String username,
    required String password,
  }) async {
    final normalizedUser = username.trim().toLowerCase();
    final trimmedPass = password;

    if (normalizedUser.isEmpty || trimmedPass.isEmpty) {
      return AuthResult.denied('Enter both administrator username and password.');
    }

    final record = _admins[normalizedUser];
    if (record == null || record.password != trimmedPass) {
      return AuthResult.denied('Invalid administrator credentials. Access denied.');
    }

    if (!record.account.isAuthorizedAdmin) {
      return AuthResult.denied('Account lacks lighthouse siren control privileges.');
    }

    return AuthResult.authenticated(record.account);
  }
}
