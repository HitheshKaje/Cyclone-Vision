import 'package:flutter/material.dart';

/// Supported lighthouse acoustic signals.
enum SirenType {
  longBlast,
  shortBlast,
  doubleBlast,
  tripleBlast,
  emergencyWarning,
}

/// Immutable specification describing a lighthouse siren signal,
/// its local demonstration audio asset, and its future ESP32 command code.
class SirenSpec {
  const SirenSpec({
    required this.type,
    required this.label,
    required this.patternCode,
    required this.description,
    required this.assetPath,
    required this.esp32Command,
    required this.requiresConfirmation,
    required this.accentColor,
    required this.icon,
  });

  final SirenType type;
  final String label;
  final String patternCode;
  final String description;

  /// Relative to `assets/` as required by `audioplayers` `AssetSource`.
  final String assetPath;

  /// Standardized command token intended for future ESP32 HTTP/MQTT firmware.
  final String esp32Command;

  /// Whether manual confirmation dialog is required before activation.
  final bool requiresConfirmation;

  final Color accentColor;
  final IconData icon;

  static const List<SirenSpec> catalog = [
    SirenSpec(
      type: SirenType.longBlast,
      label: 'Long Blast',
      patternCode: 'PROLONGED (4.5s)',
      description: 'Sustained maritime fog & harbor channel signal.',
      assetPath: 'audio/long_blast.wav',
      esp32Command: 'CMD_LONG_BLAST',
      requiresConfirmation: false,
      accentColor: Color(0xFF38BDF8),
      icon: Icons.waves_rounded,
    ),
    SirenSpec(
      type: SirenType.shortBlast,
      label: 'Short Blast',
      patternCode: 'SHORT (1.1s)',
      description: 'Brief single acoustic beacon acknowledgement tone.',
      assetPath: 'audio/short_blast.wav',
      esp32Command: 'CMD_SHORT_BLAST',
      requiresConfirmation: false,
      accentColor: Color(0xFF2DD4BF),
      icon: Icons.bolt_rounded,
    ),
    SirenSpec(
      type: SirenType.doubleBlast,
      label: 'Double Blast',
      patternCode: '2x SEQUENCE',
      description: 'Twin horn cadence indicating vessel caution advisory.',
      assetPath: 'audio/double_blast.wav',
      esp32Command: 'CMD_DOUBLE_BLAST',
      requiresConfirmation: false,
      accentColor: Color(0xFF818CF8),
      icon: Icons.looks_two_rounded,
    ),
    SirenSpec(
      type: SirenType.tripleBlast,
      label: 'Triple Blast',
      patternCode: '3x SEQUENCE',
      description: 'Three consecutive blasts for harbour hazard notice.',
      assetPath: 'audio/triple_blast.wav',
      esp32Command: 'CMD_TRIPLE_BLAST',
      requiresConfirmation: false,
      accentColor: Color(0xFFFBBF24),
      icon: Icons.looks_3_rounded,
    ),
    SirenSpec(
      type: SirenType.emergencyWarning,
      label: 'Emergency Warning',
      patternCode: 'HAZARD SWEEP',
      description: 'High-urgency wailing siren requiring admin confirmation.',
      assetPath: 'audio/emergency_warning.wav',
      esp32Command: 'CMD_EMERGENCY_WARNING',
      requiresConfirmation: true,
      accentColor: Color(0xFFEF4444),
      icon: Icons.warning_amber_rounded,
    ),
  ];

  static SirenSpec byType(SirenType type) {
    return catalog.firstWhere((spec) => spec.type == type);
  }

  static SirenSpec fromString(String? key) {
    if (key == null || key.trim().isEmpty) {
      return byType(SirenType.emergencyWarning);
    }
    final normalized = key.toLowerCase().replaceAll(RegExp(r'[^a-z0-9]'), '');
    for (final spec in catalog) {
      final nameNorm = spec.label.toLowerCase().replaceAll(RegExp(r'[^a-z0-9]'), '');
      final typeNorm = spec.type.name.toLowerCase();
      final cmdNorm = spec.esp32Command.toLowerCase().replaceAll(RegExp(r'[^a-z0-9]'), '');
      if (normalized == nameNorm || normalized == typeNorm || normalized == cmdNorm) {
        return spec;
      }
    }
    return byType(SirenType.emergencyWarning);
  }
}
