import 'package:flutter/material.dart';

import 'controllers/siren_controller.dart';
import 'screens/admin_dashboard_screen.dart';
import 'screens/admin_login_screen.dart';
import 'services/auth_service.dart';
import 'services/siren_transport.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const LighthouseSirenApp());
}

/// Root widget for the Lighthouse Siren Control System application.
/// Accepts an optional external [controller] for dependency injection in tests.
class LighthouseSirenApp extends StatefulWidget {
  const LighthouseSirenApp({
    super.key,
    this.controller,
  });

  final SirenController? controller;

  @override
  State<LighthouseSirenApp> createState() => _LighthouseSirenAppState();
}

class _LighthouseSirenAppState extends State<LighthouseSirenApp> {
  SirenController? _ownedController;

  SirenController get _effectiveController {
    return widget.controller ?? _ownedController!;
  }

  @override
  void initState() {
    super.initState();
    if (widget.controller == null) {
      _ownedController = SirenController(
        authService: DemoAdminAuthService(),
        transport: LocalAudioSirenTransport(),
      );
    }
  }

  @override
  void dispose() {
    _ownedController?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final SirenController controller = _effectiveController;

    return MaterialApp(
      title: 'Lighthouse Siren Control System',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        brightness: Brightness.dark,
        scaffoldBackgroundColor: const Color(0xFF040D1A),
        colorScheme: const ColorScheme.dark(
          primary: Color(0xFF38BDF8),
          secondary: Color(0xFF0EA5E9),
          surface: Color(0xFF0A192F),
          error: Color(0xFFEF4444),
        ),
        useMaterial3: true,
      ),
      home: AnimatedBuilder(
        animation: controller,
        builder: (BuildContext context, Widget? child) {
          if (!controller.isAuthenticated) {
            return AdminLoginScreen(controller: controller);
          }
          return AdminDashboardScreen(controller: controller);
        },
      ),
    );
  }
}
