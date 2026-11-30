import 'package:flutter/material.dart';

import '../controllers/lighthouse_controller.dart';
import '../widgets/digital_lighthouse_painter.dart';

/// Pure Digital Lighthouse interface representing an actual physical coastal lighthouse.
/// Contains ZERO on-screen buttons.
/// Operation is 100% autonomous: it listens for remote CycloSafe commands,
/// rings the siren when activated, and silences when stopped.
class DigitalLighthouseScreen extends StatefulWidget {
  const DigitalLighthouseScreen({
    super.key,
    required this.controller,
  });

  final LighthouseController controller;

  @override
  State<DigitalLighthouseScreen> createState() => _DigitalLighthouseScreenState();
}

class _DigitalLighthouseScreenState extends State<DigitalLighthouseScreen>
    with TickerProviderStateMixin {
  late final AnimationController _waveController;
  late final AnimationController _beaconController;
  late final AnimationController _pulseController;

  @override
  void initState() {
    super.initState();

    _waveController = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 6),
    )..repeat();

    _beaconController = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 4),
    )..repeat();

    _pulseController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 800),
    )..repeat(reverse: true);
  }

  @override
  void dispose() {
    _waveController.dispose();
    _beaconController.dispose();
    _pulseController.dispose();
    super.dispose();
  }

  void _showIpDialog(BuildContext context, LighthouseController controller) {
    final textController = TextEditingController(text: controller.serverUrl);
    showDialog(
      context: context,
      builder: (dialogCtx) => AlertDialog(
        backgroundColor: const Color(0xFF0F172A),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(20),
          side: const BorderSide(color: Color(0xFF334155)),
        ),
        title: const Row(
          children: [
            Icon(Icons.wifi_rounded, color: Color(0xFF38BDF8), size: 20),
            SizedBox(width: 8),
            Text(
              'Laptop Wireless IP',
              style: TextStyle(
                color: Colors.white,
                fontSize: 16,
                fontWeight: FontWeight.bold,
              ),
            ),
          ],
        ),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Enter your laptop IP to receive siren commands wirelessly over Wi-Fi:',
              style: TextStyle(color: Color(0xFF94A3B8), fontSize: 12),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: textController,
              style: const TextStyle(
                color: Colors.white,
                fontSize: 12,
                fontFamily: 'monospace',
              ),
              decoration: InputDecoration(
                filled: true,
                fillColor: const Color(0xFF020813),
                contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(10),
                  borderSide: const BorderSide(color: Color(0xFF334155)),
                ),
                enabledBorder: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(10),
                  borderSide: const BorderSide(color: Color(0xFF334155)),
                ),
                focusedBorder: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(10),
                  borderSide: const BorderSide(color: Color(0xFF38BDF8)),
                ),
              ),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogCtx).pop(),
            child: const Text('Cancel', style: TextStyle(color: Color(0xFF94A3B8))),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor: const Color(0xFF0284C7),
              foregroundColor: Colors.white,
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
            ),
            onPressed: () {
              final newUrl = textController.text.trim();
              if (newUrl.isNotEmpty) {
                controller.updateServerUrl(newUrl);
              }
              Navigator.of(dialogCtx).pop();
            },
            child: const Text('Connect'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final controller = widget.controller;

    return Scaffold(
      backgroundColor: const Color(0xFF020813),
      body: AnimatedBuilder(
        animation: Listenable.merge([
          controller,
          _waveController,
          _beaconController,
          _pulseController,
        ]),
        builder: (context, _) {
          final isSirenActive = controller.isSirenActive;
          final isConnected = controller.isConnected;

          return Stack(
            fit: StackFit.expand,
            children: [
              // 1. Digital Lighthouse Landscape Canvas (occupies the entire screen)
              CustomPaint(
                painter: DigitalLighthousePainter(
                  waveAnimation: _waveController.value,
                  beaconAnimation: isSirenActive
                      ? _pulseController.value // Fast pulsating strobe when ringing
                      : _beaconController.value, // Calm rotating sweep when normal
                  isSirenActive: isSirenActive,
                ),
              ),

              // 2. Top Minimal Station & Connectivity HUD (Tap to configure wireless laptop IP)
              SafeArea(
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 14),
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      // Station Identity (Tap to view/edit laptop server IP)
                      GestureDetector(
                        onTap: () => _showIpDialog(context, controller),
                        child: Container(
                          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                          decoration: BoxDecoration(
                            color: const Color(0xFF0F172A).withValues(alpha: 0.85),
                            borderRadius: BorderRadius.circular(20),
                            border: Border.all(
                              color: const Color(0xFF334155).withValues(alpha: 0.6),
                            ),
                          ),
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              const Icon(
                                Icons.cell_tower_rounded,
                                color: Color(0xFF38BDF8),
                                size: 15,
                              ),
                              const SizedBox(width: 6),
                              Text(
                                controller.deviceId,
                                style: const TextStyle(
                                  color: Colors.white,
                                  fontSize: 11,
                                  fontWeight: FontWeight.bold,
                                  letterSpacing: 0.8,
                                ),
                              ),
                            ],
                          ),
                        ),
                      ),

                      // Live Connection Indicator (Tap to reconnect / change IP)
                      GestureDetector(
                        onTap: () => _showIpDialog(context, controller),
                        child: Container(
                          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                          decoration: BoxDecoration(
                            color: const Color(0xFF0F172A).withValues(alpha: 0.85),
                            borderRadius: BorderRadius.circular(20),
                            border: Border.all(
                              color: isConnected
                                  ? const Color(0xFF10B981).withValues(alpha: 0.5)
                                  : const Color(0xFFEF4444).withValues(alpha: 0.4),
                            ),
                          ),
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Container(
                                width: 8,
                                height: 8,
                                decoration: BoxDecoration(
                                  shape: BoxShape.circle,
                                  color: isConnected
                                      ? const Color(0xFF10B981)
                                      : const Color(0xFFEF4444),
                                  boxShadow: [
                                    BoxShadow(
                                      color: isConnected
                                          ? const Color(0xFF10B981).withValues(alpha: 0.7)
                                          : const Color(0xFFEF4444).withValues(alpha: 0.7),
                                      blurRadius: 6,
                                      spreadRadius: 1,
                                    ),
                                  ],
                                ),
                              ),
                              const SizedBox(width: 6),
                              Text(
                                isConnected ? 'CONNECTED' : 'STANDBY',
                                style: TextStyle(
                                  color: isConnected
                                      ? const Color(0xFF6EE7B7)
                                      : const Color(0xFFFCA5A5),
                                  fontSize: 10,
                                  fontWeight: FontWeight.w700,
                                  letterSpacing: 0.5,
                                ),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),

              // 3. Bottom Controls & Status (Pure Digital Lighthouse with Volume Control)
              Positioned(
                left: 18,
                right: 18,
                bottom: 22,
                child: SafeArea(
                  top: false,
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      // Dedicated Volume Control Bar
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
                        decoration: BoxDecoration(
                          color: const Color(0xFF0F172A).withValues(alpha: 0.90),
                          borderRadius: BorderRadius.circular(18),
                          border: Border.all(
                            color: const Color(0xFF334155).withValues(alpha: 0.75),
                            width: 1.0,
                          ),
                          boxShadow: [
                            BoxShadow(
                              color: Colors.black.withValues(alpha: 0.35),
                              blurRadius: 10,
                            ),
                          ],
                        ),
                        child: Row(
                          children: [
                            Icon(
                              controller.volume == 0
                                  ? Icons.volume_off_rounded
                                  : controller.volume < 0.5
                                      ? Icons.volume_down_rounded
                                      : Icons.volume_up_rounded,
                              color: isSirenActive
                                  ? const Color(0xFFFCA5A5)
                                  : const Color(0xFF38BDF8),
                              size: 20,
                            ),
                            const SizedBox(width: 6),
                            const Text(
                              'VOLUME',
                              style: TextStyle(
                                color: Color(0xFF94A3B8),
                                fontSize: 10,
                                fontWeight: FontWeight.w800,
                                letterSpacing: 0.8,
                              ),
                            ),
                            Expanded(
                              child: SliderTheme(
                                data: SliderTheme.of(context).copyWith(
                                  activeTrackColor: isSirenActive
                                      ? const Color(0xFFEF4444)
                                      : const Color(0xFF38BDF8),
                                  inactiveTrackColor: const Color(0xFF1E293B),
                                  thumbColor: Colors.white,
                                  overlayColor: (isSirenActive
                                          ? const Color(0xFFEF4444)
                                          : const Color(0xFF38BDF8))
                                      .withValues(alpha: 0.2),
                                  trackHeight: 4,
                                  thumbShape: const RoundSliderThumbShape(
                                      enabledThumbRadius: 7),
                                ),
                                child: Slider(
                                  value: controller.volume,
                                  min: 0.0,
                                  max: 1.0,
                                  onChanged: (newVolume) {
                                    controller.setVolume(newVolume);
                                  },
                                ),
                              ),
                            ),
                            Text(
                              '${(controller.volume * 100).round()}%',
                              style: TextStyle(
                                color: isSirenActive
                                    ? const Color(0xFFFECACA)
                                    : const Color(0xFFE2E8F0),
                                fontSize: 11,
                                fontWeight: FontWeight.bold,
                                fontFeatures: const [FontFeature.tabularFigures()],
                              ),
                            ),
                          ],
                        ),
                      ),

                      const SizedBox(height: 10),

                      // Status Display Card
                      AnimatedContainer(
                        duration: const Duration(milliseconds: 300),
                        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 15),
                        decoration: BoxDecoration(
                          color: isSirenActive
                              ? const Color(0xFF7F1D1D).withValues(alpha: 0.92)
                              : const Color(0xFF0F172A).withValues(alpha: 0.85),
                          borderRadius: BorderRadius.circular(22),
                          border: Border.all(
                            color: isSirenActive
                                ? const Color(0xFFEF4444)
                                : const Color(0xFF334155).withValues(alpha: 0.7),
                            width: isSirenActive ? 2.0 : 1.0,
                          ),
                          boxShadow: [
                            BoxShadow(
                              color: isSirenActive
                                  ? const Color(0xFFEF4444).withValues(alpha: 0.40)
                                  : Colors.black.withValues(alpha: 0.4),
                              blurRadius: isSirenActive ? 22 : 10,
                              spreadRadius: isSirenActive ? 2 : 0,
                            ),
                          ],
                        ),
                        child: Row(
                          children: [
                            // Status Icon
                            Container(
                              padding: const EdgeInsets.all(10),
                              decoration: BoxDecoration(
                                shape: BoxShape.circle,
                                color: isSirenActive
                                    ? const Color(0xFFEF4444).withValues(alpha: 0.25)
                                    : const Color(0xFF10B981).withValues(alpha: 0.15),
                                border: Border.all(
                                  color: isSirenActive
                                      ? const Color(0xFFEF4444)
                                      : const Color(0xFF10B981),
                                ),
                              ),
                              child: isSirenActive
                                  ? const Icon(
                                      Icons.warning_amber_rounded,
                                      color: Color(0xFFFCA5A5),
                                      size: 24,
                                    )
                                  : const Icon(
                                      Icons.shield_outlined,
                                      color: Color(0xFF6EE7B7),
                                      size: 24,
                                    ),
                            ),

                            const SizedBox(width: 14),

                            // Status Info
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                  Row(
                                    children: [
                                      Text(
                                        isSirenActive ? 'SIREN ACTIVE' : 'STATUS: NORMAL',
                                        style: TextStyle(
                                          color: isSirenActive
                                              ? Colors.white
                                              : const Color(0xFFF8FAFC),
                                          fontSize: 15,
                                          fontWeight: FontWeight.w900,
                                          letterSpacing: 0.6,
                                        ),
                                      ),
                                      if (isSirenActive) ...[
                                        const SizedBox(width: 8),
                                        Container(
                                          padding: const EdgeInsets.symmetric(
                                              horizontal: 6, vertical: 2),
                                          decoration: BoxDecoration(
                                            color: Colors.redAccent,
                                            borderRadius: BorderRadius.circular(6),
                                          ),
                                          child: const Text(
                                            'RINGING',
                                            style: TextStyle(
                                              color: Colors.white,
                                              fontSize: 9,
                                              fontWeight: FontWeight.bold,
                                            ),
                                          ),
                                        ),
                                      ],
                                    ],
                                  ),
                                  const SizedBox(height: 3),
                                  Text(
                                    isSirenActive
                                        ? '${controller.activeSiren.label} (${controller.activeSiren.patternCode})'
                                        : 'Acoustic Siren Standby • Beacon: OFF',
                                    style: TextStyle(
                                      color: isSirenActive
                                          ? const Color(0xFFFECACA)
                                          : const Color(0xFF94A3B8),
                                      fontSize: 12,
                                      fontWeight: FontWeight.w500,
                                    ),
                                  ),
                                ],
                              ),
                            ),

                            // Animated Sound Wave Indicator (active when siren is ringing)
                            if (isSirenActive)
                              Row(
                                mainAxisSize: MainAxisSize.min,
                                children: List.generate(3, (index) {
                                  final animVal = (_pulseController.value + (index * 0.3)) % 1.0;
                                  return Container(
                                    margin: const EdgeInsets.symmetric(horizontal: 1.5),
                                    width: 3.5,
                                    height: 12 + 14 * animVal,
                                    decoration: BoxDecoration(
                                      color: const Color(0xFFFCA5A5),
                                      borderRadius: BorderRadius.circular(2),
                                    ),
                                  );
                                }),
                              ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          );
        },
      ),
    );
  }
}
