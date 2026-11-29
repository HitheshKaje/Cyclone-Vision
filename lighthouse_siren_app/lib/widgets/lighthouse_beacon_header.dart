import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../models/siren_state.dart';

/// Maritime dark-navy header showing lighthouse beacon visualization,
/// station health status, and prominent siren ON / PAUSED / OFF indicator.
class LighthouseBeaconHeader extends StatefulWidget {
  const LighthouseBeaconHeader({
    super.key,
    required this.snapshot,
    required this.adminDisplayName,
    required this.onLogout,
  });

  final SirenSystemSnapshot snapshot;
  final String adminDisplayName;
  final VoidCallback onLogout;

  @override
  State<LighthouseBeaconHeader> createState() => _LighthouseBeaconHeaderState();
}

class _LighthouseBeaconHeaderState extends State<LighthouseBeaconHeader>
    with SingleTickerProviderStateMixin {
  late final AnimationController _beamController;

  @override
  void initState() {
    super.initState();
    _beamController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 2200),
    );
    if (widget.snapshot.isSirenOn) {
      _beamController.repeat();
    }
  }

  @override
  void didUpdateWidget(covariant LighthouseBeaconHeader oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.snapshot.isSirenOn && !_beamController.isAnimating) {
      _beamController.repeat();
    } else if (!widget.snapshot.isSirenOn && _beamController.isAnimating) {
      _beamController.stop();
      _beamController.value = 0.0;
    }
  }

  @override
  void dispose() {
    _beamController.dispose();
    super.dispose();
  }

  Color _statusAccent() {
    switch (widget.snapshot.playbackStatus) {
      case PlaybackStatus.playing:
        return widget.snapshot.activeSiren?.accentColor ??
            const Color(0xFF38BDF8);
      case PlaybackStatus.paused:
        return const Color(0xFFF59E0B);
      case PlaybackStatus.off:
        return const Color(0xFF64748B);
    }
  }

  @override
  Widget build(BuildContext context) {
    final Color statusColor = _statusAccent();
    final bool isOn = widget.snapshot.isSirenOn;
    final bool isPaused = widget.snapshot.isSirenPaused;

    return Container(
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(20),
        gradient: const LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: <Color>[
            Color(0xFF0A1D37),
            Color(0xFF0F2B4E),
            Color(0xFF07162B),
          ],
        ),
        border: Border.all(
          color: isOn
              ? statusColor.withAlpha(180)
              : const Color(0xFF1E3A5F),
          width: isOn ? 1.6 : 1.0,
        ),
        boxShadow: <BoxShadow>[
          BoxShadow(
            color: (isOn ? statusColor : const Color(0xFF020617)).withAlpha(65),
            blurRadius: isOn ? 24 : 14,
            offset: const Offset(0, 8),
          ),
        ],
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.circular(20),
        child: Stack(
          children: <Widget>[
            Positioned.fill(
              child: AnimatedBuilder(
                animation: _beamController,
                builder: (BuildContext context, Widget? child) {
                  return CustomPaint(
                    painter: _LighthouseScenePainter(
                      progress: _beamController.value,
                      isActive: isOn,
                      beamColor: statusColor,
                    ),
                  );
                },
              ),
            ),
            Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: <Widget>[
                  Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: <Widget>[
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: <Widget>[
                            Wrap(
                              spacing: 8,
                              runSpacing: 6,
                              children: <Widget>[
                                _BadgeChip(
                                  icon: Icons.cell_tower_rounded,
                                  label: widget.snapshot.systemOnline
                                      ? 'SYSTEM ONLINE'
                                      : 'SYSTEM OFFLINE',
                                  color: widget.snapshot.systemOnline
                                      ? const Color(0xFF10B981)
                                      : const Color(0xFFEF4444),
                                ),
                                _BadgeChip(
                                  icon: Icons.devices_rounded,
                                  label: widget.snapshot.transportMode ==
                                          SirenTransportMode.localMobileDemo
                                      ? 'MOBILE DEMO AUDIO'
                                      : 'ESP32 IOT READY',
                                  color: const Color(0xFF38BDF8),
                                ),
                              ],
                            ),
                            const SizedBox(height: 10),
                            Text(
                              widget.snapshot.stationName,
                              style: const TextStyle(
                                color: Color(0xFFF8FAFC),
                                fontSize: 18,
                                fontWeight: FontWeight.w700,
                                letterSpacing: 0.2,
                              ),
                            ),
                            const SizedBox(height: 2),
                            Text(
                              'Operator: ${widget.adminDisplayName}',
                              style: const TextStyle(
                                color: Color(0xFF94A3B8),
                                fontSize: 12.5,
                              ),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(width: 8),
                      IconButton(
                        tooltip: 'Sign out administrator',
                        onPressed: widget.onLogout,
                        style: IconButton.styleFrom(
                          backgroundColor: const Color(0xFF0F2947),
                          foregroundColor: const Color(0xFFE2E8F0),
                          side: const BorderSide(color: Color(0xFF284B77)),
                        ),
                        icon: const Icon(Icons.logout_rounded, size: 20),
                      ),
                    ],
                  ),
                  const SizedBox(height: 14),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 14,
                      vertical: 12,
                    ),
                    decoration: BoxDecoration(
                      color: const Color(0xCC061325),
                      borderRadius: BorderRadius.circular(14),
                      border: Border.all(color: statusColor.withAlpha(110)),
                    ),
                    child: Row(
                      children: <Widget>[
                        Container(
                          width: 14,
                          height: 14,
                          decoration: BoxDecoration(
                            shape: BoxShape.circle,
                            color: statusColor,
                            boxShadow: <BoxShadow>[
                              BoxShadow(
                                color: statusColor.withAlpha(isOn ? 200 : 80),
                                blurRadius: isOn ? 12 : 4,
                                spreadRadius: isOn ? 2 : 0,
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: <Widget>[
                              Text(
                                'SIREN STATUS: ${widget.snapshot.statusLabel}',
                                style: TextStyle(
                                  color: statusColor,
                                  fontSize: 13.5,
                                  fontWeight: FontWeight.w800,
                                  letterSpacing: 0.9,
                                ),
                              ),
                              const SizedBox(height: 2),
                              Text(
                                isOn
                                    ? 'Active: ${widget.snapshot.activeSiren?.label ?? widget.snapshot.selectedSiren.label}'
                                    : isPaused
                                        ? 'Paused: ${widget.snapshot.activeSiren?.label ?? widget.snapshot.selectedSiren.label}'
                                        : 'Standby — No siren active (manual trigger required)',
                                style: const TextStyle(
                                  color: Color(0xFFCBD5E1),
                                  fontSize: 12.5,
                                ),
                              ),
                            ],
                          ),
                        ),
                        Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 10,
                            vertical: 5,
                          ),
                          decoration: BoxDecoration(
                            color: statusColor.withAlpha(38),
                            borderRadius: BorderRadius.circular(999),
                            border: Border.all(color: statusColor.withAlpha(130)),
                          ),
                          child: Text(
                            widget.snapshot.statusLabel,
                            style: TextStyle(
                              color: statusColor,
                              fontSize: 12,
                              fontWeight: FontWeight.w800,
                            ),
                          ),
                        ),
                      ],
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
}

class _BadgeChip extends StatelessWidget {
  const _BadgeChip({
    required this.icon,
    required this.label,
    required this.color,
  });

  final IconData icon;
  final String label;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
      decoration: BoxDecoration(
        color: color.withAlpha(32),
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: color.withAlpha(110)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: <Widget>[
          Icon(icon, size: 13, color: color),
          const SizedBox(width: 5),
          Text(
            label,
            style: TextStyle(
              color: color,
              fontSize: 10.5,
              fontWeight: FontWeight.w700,
              letterSpacing: 0.5,
            ),
          ),
        ],
      ),
    );
  }
}

class _LighthouseScenePainter extends CustomPainter {
  _LighthouseScenePainter({
    required this.progress,
    required this.isActive,
    required this.beamColor,
  });

  final double progress;
  final bool isActive;
  final Color beamColor;

  @override
  void paint(Canvas canvas, Size size) {
    // Ocean waves silhouette at bottom
    final Path wavePath = Path()..moveTo(0, size.height);
    for (double x = 0; x <= size.width; x += 12) {
      final double y = size.height -
          14 +
          math.sin((x / 36) + (progress * math.pi * 2)) * 4;
      wavePath.lineTo(x, y);
    }
    wavePath
      ..lineTo(size.width, size.height)
      ..close();

    final Paint wavePaint = Paint()..color = const Color(0xFF0A2444);
    canvas.drawPath(wavePath, wavePaint);

    // Subtle lighthouse silhouette on the right background
    final double towerCenterX = size.width - 52;
    final double lanternY = size.height * 0.42;

    if (isActive) {
      final double sweepAngle =
          -0.25 + math.sin(progress * math.pi * 2) * 0.28;
      final Path leftBeam = Path()
        ..moveTo(towerCenterX, lanternY)
        ..lineTo(
          towerCenterX - size.width * 0.78,
          lanternY + math.tan(sweepAngle - 0.14) * 140,
        )
        ..lineTo(
          towerCenterX - size.width * 0.78,
          lanternY + math.tan(sweepAngle + 0.14) * 140,
        )
        ..close();

      final Paint beamPaint = Paint()
        ..shader = LinearGradient(
          begin: Alignment.centerRight,
          end: Alignment.centerLeft,
          colors: <Color>[
            beamColor.withAlpha(85),
            beamColor.withAlpha(10),
          ],
        ).createShader(Rect.fromLTWH(0, 0, size.width, size.height));
      canvas.drawPath(leftBeam, beamPaint);
    }

    final Paint towerPaint = Paint()..color = const Color(0x331E3A5F);
    final Path tower = Path()
      ..moveTo(towerCenterX - 13, size.height - 10)
      ..lineTo(towerCenterX - 8, lanternY + 12)
      ..lineTo(towerCenterX + 8, lanternY + 12)
      ..lineTo(towerCenterX + 13, size.height - 10)
      ..close();
    canvas.drawPath(tower, towerPaint);

    final Paint lanternPaint = Paint()
      ..color = isActive ? beamColor.withAlpha(170) : const Color(0x4438BDF8);
    canvas.drawCircle(Offset(towerCenterX, lanternY + 4), 7, lanternPaint);
  }

  @override
  bool shouldRepaint(covariant _LighthouseScenePainter oldDelegate) {
    return oldDelegate.progress != progress ||
        oldDelegate.isActive != isActive ||
        oldDelegate.beamColor != beamColor;
  }
}
