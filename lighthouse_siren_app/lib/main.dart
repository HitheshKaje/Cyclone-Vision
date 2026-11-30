import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'controllers/lighthouse_controller.dart';
import 'screens/digital_lighthouse_screen.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();

  // Fix orientation to portrait for optimal lighthouse tower display
  SystemChrome.setPreferredOrientations([
    DeviceOrientation.portraitUp,
    DeviceOrientation.portraitDown,
  ]);

  // Immersive edge-to-edge dark system UI
  SystemChrome.setSystemUIOverlayStyle(
    const SystemUiOverlayStyle(
      statusBarColor: Colors.transparent,
      statusBarIconBrightness: Brightness.light,
      systemNavigationBarColor: Color(0xFF020813),
      systemNavigationBarIconBrightness: Brightness.light,
    ),
  );

  runApp(const DigitalLighthouseApp());
}

/// Root widget for the Digital Lighthouse mobile application.
/// Acts as a responsive digital siren receiver unit for CycloSafe.
class DigitalLighthouseApp extends StatefulWidget {
  const DigitalLighthouseApp({
    super.key,
    this.controller,
  });

  final LighthouseController? controller;

  @override
  State<DigitalLighthouseApp> createState() => _DigitalLighthouseAppState();
}

class _DigitalLighthouseAppState extends State<DigitalLighthouseApp> {
  LighthouseController? _ownedController;

  LighthouseController get _effectiveController {
    return widget.controller ?? _ownedController!;
  }

  @override
  void initState() {
    super.initState();
    if (widget.controller == null) {
      _ownedController = LighthouseController();
    }
  }

  @override
  void dispose() {
    _ownedController?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Digital Lighthouse',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        brightness: Brightness.dark,
        scaffoldBackgroundColor: const Color(0xFF020813),
        colorScheme: const ColorScheme.dark(
          primary: Color(0xFF38BDF8),
          secondary: Color(0xFF0EA5E9),
          surface: Color(0xFF0F172A),
          error: Color(0xFFEF4444),
        ),
        useMaterial3: true,
      ),
      home: DigitalLighthouseScreen(
        controller: _effectiveController,
      ),
    );
  }
}
