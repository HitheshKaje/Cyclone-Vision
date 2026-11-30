import 'dart:math' as math;
import 'package:flutter/material.dart';

/// Highly detailed procedural painter that renders an authentic coastal lighthouse,
/// dynamic ocean waves, atmospheric night sky, and active dual-mode navigational/emergency beacon.
class DigitalLighthousePainter extends CustomPainter {
  DigitalLighthousePainter({
    required this.waveAnimation,
    required this.beaconAnimation,
    required this.isSirenActive,
  });

  final double waveAnimation; // 0.0 to 1.0 (continuous wave phase)
  final double beaconAnimation; // 0.0 to 1.0 (rotation & strobe phase)
  final bool isSirenActive;

  @override
  void paint(Canvas canvas, Size size) {
    _drawSkyAndAtmosphere(canvas, size);
    _drawStarsAndMoon(canvas, size);
    _drawOceanAndWaves(canvas, size);
    _drawRockyIslandBase(canvas, size);
    _drawLighthouseTower(canvas, size);
    _drawBeaconLights(canvas, size);
  }

  void _drawSkyAndAtmosphere(Canvas canvas, Size size) {
    final Rect skyRect = Rect.fromLTWH(0, 0, size.width, size.height);
    final Paint skyPaint = Paint()
      ..shader = const LinearGradient(
        begin: Alignment.topCenter,
        end: Alignment.bottomCenter,
        colors: [
          Color(0xFF020617), // Midnight Abyss
          Color(0xFF071329), // Deep Coastal Navy
          Color(0xFF0B1F3D), // Sea-level Horizon
        ],
        stops: [0.0, 0.55, 1.0],
      ).createShader(skyRect);

    canvas.drawRect(skyRect, skyPaint);

    // Subtle atmospheric horizon glow
    final Paint horizonGlow = Paint()
      ..shader = RadialGradient(
        center: const Alignment(0.0, 0.5),
        radius: 1.2,
        colors: [
          const Color(0xFF1E3A8A).withValues(alpha: 0.18),
          Colors.transparent,
        ],
      ).createShader(skyRect);
    canvas.drawRect(skyRect, horizonGlow);
  }

  void _drawStarsAndMoon(Canvas canvas, Size size) {
    // Elegant crescent moon in upper-right corner
    final moonCenter = Offset(size.width * 0.82, size.height * 0.12);
    final moonRadius = size.width * 0.065;

    // Lunar atmospheric halo
    final moonHalo = Paint()
      ..shader = RadialGradient(
        colors: [
          const Color(0xFFE2E8F0).withValues(alpha: 0.22),
          const Color(0xFF94A3B8).withValues(alpha: 0.06),
          Colors.transparent,
        ],
      ).createShader(Rect.fromCircle(center: moonCenter, radius: moonRadius * 3.2));
    canvas.drawCircle(moonCenter, moonRadius * 3.2, moonHalo);

    // Moon body
    final moonPaint = Paint()..color = const Color(0xFFF8FAFC);
    canvas.drawCircle(moonCenter, moonRadius, moonPaint);

    // Moon shadow for crescent phase
    final shadowPaint = Paint()..color = const Color(0xFF071329);
    canvas.drawCircle(
      Offset(moonCenter.dx - moonRadius * 0.42, moonCenter.dy - moonRadius * 0.22),
      moonRadius * 0.92,
      shadowPaint,
    );

    // Twinkling stars
    final starPaint = Paint()..color = Colors.white;
    final starCoords = [
      const Offset(0.12, 0.08),
      const Offset(0.25, 0.14),
      const Offset(0.38, 0.06),
      const Offset(0.52, 0.12),
      const Offset(0.68, 0.07),
      const Offset(0.18, 0.22),
      const Offset(0.32, 0.28),
      const Offset(0.62, 0.24),
      const Offset(0.88, 0.28),
      const Offset(0.08, 0.35),
      const Offset(0.48, 0.36),
    ];

    for (int i = 0; i < starCoords.length; i++) {
      final pos = Offset(starCoords[i].dx * size.width, starCoords[i].dy * size.height);
      final shimmer = 0.4 + 0.6 * math.sin((beaconAnimation * 2 * math.pi) + (i * 0.8)).abs();
      starPaint.color = Colors.white.withValues(alpha: shimmer * 0.85);
      final r = (i % 3 == 0) ? 1.8 : 1.2;
      canvas.drawCircle(pos, r, starPaint);
    }
  }

  void _drawOceanAndWaves(Canvas canvas, Size size) {
    final horizonY = size.height * 0.68;
    final w = size.width;
    final h = size.height;

    // Ocean deep gradient
    final oceanRect = Rect.fromLTWH(0, horizonY, w, h - horizonY);
    final oceanPaint = Paint()
      ..shader = const LinearGradient(
        begin: Alignment.topCenter,
        end: Alignment.bottomCenter,
        colors: [
          Color(0xFF04142B),
          Color(0xFF020B18),
        ],
      ).createShader(oceanRect);
    canvas.drawRect(oceanRect, oceanPaint);

    // Multi-layer animated wave swells
    final wavePaint = Paint()
      ..style = PaintingStyle.fill;

    // Layer 1 (Distant ocean swell)
    final path1 = Path();
    path1.moveTo(0, horizonY);
    for (double x = 0; x <= w; x += 15) {
      final y = horizonY + 5 * math.sin((x / w * 4 * math.pi) + (waveAnimation * 2 * math.pi));
      path1.lineTo(x, y);
    }
    path1.lineTo(w, h);
    path1.lineTo(0, h);
    path1.close();
    wavePaint.color = const Color(0xFF082247).withValues(alpha: 0.55);
    canvas.drawPath(path1, wavePaint);

    // Layer 2 (Mid-ground swell)
    final path2 = Path();
    final midY = horizonY + size.height * 0.08;
    path2.moveTo(0, midY);
    for (double x = 0; x <= w; x += 12) {
      final y = midY + 7 * math.cos((x / w * 5 * math.pi) - (waveAnimation * 2 * math.pi));
      path2.lineTo(x, y);
    }
    path2.lineTo(w, h);
    path2.lineTo(0, h);
    path2.close();
    wavePaint.color = const Color(0xFF0A2B5C).withValues(alpha: 0.45);
    canvas.drawPath(path2, wavePaint);

    // Layer 3 (Foreground breakers)
    final path3 = Path();
    final foreY = horizonY + size.height * 0.16;
    path3.moveTo(0, foreY);
    for (double x = 0; x <= w; x += 10) {
      final y = foreY + 9 * math.sin((x / w * 6 * math.pi) + (waveAnimation * 3 * math.pi));
      path3.lineTo(x, y);
    }
    path3.lineTo(w, h);
    path3.lineTo(0, h);
    path3.close();
    wavePaint.color = const Color(0xFF0E3A75).withValues(alpha: 0.35);
    canvas.drawPath(path3, wavePaint);
  }

  void _drawRockyIslandBase(Canvas canvas, Size size) {
    final w = size.width;
    final h = size.height;
    final rockTopY = h * 0.72;

    // Textured rocky cliff foundation for the lighthouse
    final rockPath = Path();
    rockPath.moveTo(w * 0.18, h);
    rockPath.lineTo(w * 0.22, rockTopY + 28);
    rockPath.lineTo(w * 0.28, rockTopY + 12);
    rockPath.lineTo(w * 0.35, rockTopY + 4);
    rockPath.lineTo(w * 0.44, rockTopY);
    rockPath.lineTo(w * 0.56, rockTopY);
    rockPath.lineTo(w * 0.65, rockTopY + 6);
    rockPath.lineTo(w * 0.74, rockTopY + 18);
    rockPath.lineTo(w * 0.82, rockTopY + 36);
    rockPath.lineTo(w * 0.88, h);
    rockPath.close();

    final rockPaint = Paint()
      ..shader = const LinearGradient(
        begin: Alignment.topCenter,
        end: Alignment.bottomCenter,
        colors: [
          Color(0xFF1E293B),
          Color(0xFF0F172A),
          Color(0xFF020617),
        ],
      ).createShader(Rect.fromLTWH(w * 0.18, rockTopY, w * 0.70, h - rockTopY));

    canvas.drawPath(rockPath, rockPaint);

    // Rock edge highlights (cliff facets)
    final highlightPaint = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.8
      ..color = const Color(0xFF334155).withValues(alpha: 0.6);
    canvas.drawPath(rockPath, highlightPaint);
  }

  void _drawLighthouseTower(Canvas canvas, Size size) {
    final w = size.width;
    final h = size.height;

    // Anchor coordinates for tower
    final double towerBaseY = h * 0.72;
    final double towerTopY = h * 0.30;
    final double towerHeight = towerBaseY - towerTopY;

    final double baseHalfW = w * 0.145;
    final double topHalfW = w * 0.088;
    final double centerX = w * 0.50;

    // 1. Stone Foundation Plinth
    final plinthRect = Rect.fromCenter(
      center: Offset(centerX, towerBaseY + 6),
      width: baseHalfW * 2.3,
      height: 16,
    );
    final plinthPaint = Paint()
      ..shader = const LinearGradient(
        colors: [Color(0xFF334155), Color(0xFF1E293B), Color(0xFF0F172A)],
      ).createShader(plinthRect);
    canvas.drawRRect(RRect.fromRectAndRadius(plinthRect, const Radius.circular(4)), plinthPaint);

    // 2. Tower Body (Classical Tapered Cylindrical Shaft)
    final towerPath = Path();
    towerPath.moveTo(centerX - topHalfW, towerTopY);
    towerPath.lineTo(centerX + topHalfW, towerTopY);
    towerPath.lineTo(centerX + baseHalfW, towerBaseY);
    towerPath.lineTo(centerX - baseHalfW, towerBaseY);
    towerPath.close();

    // Clip to tower outline to paint realistic curved horizontal stripes
    canvas.save();
    canvas.clipPath(towerPath);

    // Alternating maritime stripes (Deep Crimson Red & Crisp White)
    final int stripeCount = 6;
    final double stripeHeight = towerHeight / stripeCount;

    for (int i = 0; i < stripeCount; i++) {
      final double sY = towerTopY + (i * stripeHeight);
      final Rect stripeRect = Rect.fromLTWH(centerX - baseHalfW * 1.2, sY, baseHalfW * 2.4, stripeHeight);

      final bool isRed = (i % 2 == 1);
      final List<Color> stripeColors = isRed
          ? [
              const Color(0xFFDC2626), // Highlight crimson
              const Color(0xFFB91C1C), // Mid crimson
              const Color(0xFF7F1D1D), // Shadow crimson
            ]
          : [
              const Color(0xFFFFFFFF), // Highlight white
              const Color(0xFFE2E8F0), // Mid white
              const Color(0xFF94A3B8), // Shadow slate
            ];

      final Paint stripePaint = Paint()
        ..shader = LinearGradient(
          begin: Alignment.centerLeft,
          end: Alignment.centerRight,
          colors: stripeColors,
          stops: const [0.1, 0.45, 0.95],
        ).createShader(stripeRect);

      canvas.drawRect(stripeRect, stripePaint);
    }

    // Windows with warm amber glow
    final windowYs = [towerTopY + towerHeight * 0.28, towerTopY + towerHeight * 0.58];
    for (final wy in windowYs) {
      final winRect = Rect.fromCenter(center: Offset(centerX, wy), width: 10, height: 16);
      canvas.drawRRect(
        RRect.fromRectAndRadius(winRect, const Radius.circular(5)),
        Paint()..color = const Color(0xFFFDE68A).withValues(alpha: 0.85),
      );
      canvas.drawRRect(
        RRect.fromRectAndRadius(winRect, const Radius.circular(5)),
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = 1.2
          ..color = const Color(0xFF1E293B),
      );
    }

    canvas.restore();

    // Tower border stroke
    canvas.drawPath(
      towerPath,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.5
        ..color = const Color(0xFF0F172A),
    );

    // 3. Catwalk Gallery & Cornice Deck
    final double galleryY = towerTopY;
    final Rect deckRect = Rect.fromCenter(
      center: Offset(centerX, galleryY),
      width: topHalfW * 2.5,
      height: 9,
    );
    canvas.drawRRect(
      RRect.fromRectAndRadius(deckRect, const Radius.circular(3)),
      Paint()..color = const Color(0xFF1E293B),
    );

    // Railing balusters
    final railingPaint = Paint()
      ..color = const Color(0xFF475569)
      ..strokeWidth = 1.6;
    canvas.drawLine(
      Offset(centerX - topHalfW * 1.25, galleryY - 14),
      Offset(centerX + topHalfW * 1.25, galleryY - 14),
      railingPaint,
    );
    for (double rx = -topHalfW * 1.15; rx <= topHalfW * 1.15; rx += 8) {
      canvas.drawLine(
        Offset(centerX + rx, galleryY),
        Offset(centerX + rx, galleryY - 14),
        railingPaint,
      );
    }

    // 4. Lantern Room (Glass Enclosure)
    final double lanternH = size.height * 0.055;
    final double lanternW = topHalfW * 1.65;
    final double lanternY = galleryY - 10 - lanternH;

    final lanternRect = Rect.fromLTWH(
      centerX - lanternW / 2,
      lanternY,
      lanternW,
      lanternH,
    );

    // Glass interior glow
    final Color interiorGlassColor = isSirenActive
        ? const Color(0xFFEF4444).withValues(alpha: 0.40)
        : const Color(0xFFFEF08A).withValues(alpha: 0.35);

    canvas.drawRect(lanternRect, Paint()..color = interiorGlassColor);

    // Glass mullion struts
    final strutPaint = Paint()
      ..color = const Color(0xFF1E293B)
      ..strokeWidth = 2.2;
    canvas.drawRect(
      lanternRect,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2.0
        ..color = const Color(0xFF0F172A),
    );
    canvas.drawLine(
      Offset(centerX - lanternW * 0.25, lanternY),
      Offset(centerX - lanternW * 0.25, lanternY + lanternH),
      strutPaint,
    );
    canvas.drawLine(
      Offset(centerX + lanternW * 0.25, lanternY),
      Offset(centerX + lanternW * 0.25, lanternY + lanternH),
      strutPaint,
    );

    // 5. Dome Roof & Atmospheric Spire
    final domePath = Path();
    final double domeBaseY = lanternY;
    final double domeTopY = lanternY - 18;
    domePath.moveTo(centerX - lanternW * 0.58, domeBaseY);
    domePath.quadraticBezierTo(centerX, domeTopY, centerX + lanternW * 0.58, domeBaseY);
    domePath.close();

    canvas.drawPath(
      domePath,
      Paint()
        ..shader = const LinearGradient(
          colors: [Color(0xFF334155), Color(0xFF1E293B), Color(0xFF0F172A)],
        ).createShader(Rect.fromLTWH(centerX - lanternW / 2, domeTopY, lanternW, 18)),
    );

    // Spire needle
    canvas.drawLine(
      Offset(centerX, domeTopY),
      Offset(centerX, domeTopY - 22),
      Paint()
        ..color = const Color(0xFF64748B)
        ..strokeWidth = 2.2,
    );
    canvas.drawCircle(Offset(centerX, domeTopY - 22), 2.8, Paint()..color = const Color(0xFFCBD5E1));
  }

  void _drawBeaconLights(Canvas canvas, Size size) {
    final centerX = size.width * 0.50;
    final lanternCenterY = size.height * 0.30 - 10 - (size.height * 0.055) / 2;
    final beaconOrigin = Offset(centerX, lanternCenterY);

    if (isSirenActive) {
      // ==========================================
      // EMERGENCY WARNING SIREN BEACON (FLASHING RED)
      // ==========================================
      final strobePulse = (math.sin(beaconAnimation * 8 * math.pi) + 1.0) / 2.0; // Fast strobe oscillation
      final beamAngle = (beaconAnimation * 4 * math.pi); // Rotating hazard beam

      // Volumetric rotating dual emergency light beams
      _drawRotatingCones(
        canvas: canvas,
        origin: beaconOrigin,
        angle: beamAngle,
        radius: size.width * 1.5,
        beamWidth: 0.42,
        color: const Color(0xFFEF4444),
        alpha: 0.45 * (0.6 + 0.4 * strobePulse),
      );

      // Huge radial red emergency flare halo
      final haloRadius = size.width * (0.35 + 0.25 * strobePulse);
      final redHalo = Paint()
        ..shader = RadialGradient(
          colors: [
            const Color(0xFFFF0033).withValues(alpha: 0.90 * strobePulse),
            const Color(0xFFDC2626).withValues(alpha: 0.45 * strobePulse),
            const Color(0xFF991B1B).withValues(alpha: 0.15 * strobePulse),
            Colors.transparent,
          ],
          stops: const [0.0, 0.25, 0.65, 1.0],
        ).createShader(Rect.fromCircle(center: beaconOrigin, radius: haloRadius));
      canvas.drawCircle(beaconOrigin, haloRadius, redHalo);

      // Blinding white-hot core
      canvas.drawCircle(
        beaconOrigin,
        9.0 * (0.8 + 0.4 * strobePulse),
        Paint()..color = Colors.white.withValues(alpha: 0.95),
      );

      // Red water reflection highlight on ocean waves below
      final waterReflectRect = Rect.fromCenter(
        center: Offset(centerX, size.height * 0.76),
        width: size.width * 0.70 * (0.6 + 0.4 * strobePulse),
        height: 18,
      );
      final waterGlow = Paint()
        ..shader = RadialGradient(
          colors: [
            const Color(0xFFEF4444).withValues(alpha: 0.35 * strobePulse),
            Colors.transparent,
          ],
        ).createShader(waterReflectRect);
      canvas.drawOval(waterReflectRect, waterGlow);
    } else {
      // ==========================================
      // NORMAL CONDITION (CALM AMBIENT NAVIGATIONAL BEAM)
      // ==========================================
      // Steady gentle warm lantern glow; red beacon is completely OFF
      final sweepAngle = beaconAnimation * 2 * math.pi;

      // Soft ambient navigational sweep
      _drawRotatingCones(
        canvas: canvas,
        origin: beaconOrigin,
        angle: sweepAngle,
        radius: size.width * 1.25,
        beamWidth: 0.28,
        color: const Color(0xFFFDE047),
        alpha: 0.16,
      );

      // Soft golden lens bulb
      final normalGlow = Paint()
        ..shader = RadialGradient(
          colors: [
            const Color(0xFFFEF08A).withValues(alpha: 0.85),
            const Color(0xFFFBBF24).withValues(alpha: 0.30),
            Colors.transparent,
          ],
        ).createShader(Rect.fromCircle(center: beaconOrigin, radius: 24));
      canvas.drawCircle(beaconOrigin, 24, normalGlow);
      canvas.drawCircle(beaconOrigin, 4.5, Paint()..color = const Color(0xFFFFFBEB));

      // The unlit red emergency strobe lamp sits idle/dark inside the upper cupola
      canvas.drawCircle(
        Offset(centerX, beaconOrigin.dy - 12),
        3.2,
        Paint()..color = const Color(0xFF450A0A), // Dark inactive ruby glass
      );
    }
  }

  void _drawRotatingCones({
    required Canvas canvas,
    required Offset origin,
    required double angle,
    required double radius,
    required double beamWidth,
    required Color color,
    required double alpha,
  }) {
    // Forward Beam
    _drawSingleBeam(canvas, origin, angle, radius, beamWidth, color, alpha);
    // Opposing 180-degree Beam
    _drawSingleBeam(canvas, origin, angle + math.pi, radius, beamWidth, color, alpha * 0.75);
  }

  void _drawSingleBeam(
    Canvas canvas,
    Offset origin,
    double angle,
    double radius,
    double beamWidth,
    Color color,
    double alpha,
  ) {
    final p1 = Offset(
      origin.dx + radius * math.cos(angle - beamWidth / 2),
      origin.dy + radius * math.sin(angle - beamWidth / 2),
    );
    final p2 = Offset(
      origin.dx + radius * math.cos(angle + beamWidth / 2),
      origin.dy + radius * math.sin(angle + beamWidth / 2),
    );

    final beamPath = Path()
      ..moveTo(origin.dx, origin.dy)
      ..lineTo(p1.dx, p1.dy)
      ..lineTo(p2.dx, p2.dy)
      ..close();

    final beamPaint = Paint()
      ..shader = RadialGradient(
        center: Alignment(
          (origin.dx / canvas.getLocalClipBounds().width) * 2 - 1,
          (origin.dy / canvas.getLocalClipBounds().height) * 2 - 1,
        ),
        radius: 1.0,
        colors: [
          color.withValues(alpha: alpha.clamp(0.0, 1.0)),
          color.withValues(alpha: (alpha * 0.4).clamp(0.0, 1.0)),
          Colors.transparent,
        ],
        stops: const [0.0, 0.45, 1.0],
      ).createShader(Rect.fromCircle(center: origin, radius: radius));

    canvas.drawPath(beamPath, beamPaint);
  }

  @override
  bool shouldRepaint(covariant DigitalLighthousePainter oldDelegate) {
    return oldDelegate.waveAnimation != waveAnimation ||
        oldDelegate.beaconAnimation != beaconAnimation ||
        oldDelegate.isSirenActive != isSirenActive;
  }
}
