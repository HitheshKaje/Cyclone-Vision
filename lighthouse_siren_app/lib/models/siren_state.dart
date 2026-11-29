import 'siren_type.dart';

/// Current acoustic state of the lighthouse siren.
enum PlaybackStatus {
  off,
  playing,
  paused,
}

/// Transport mode allowing clean transition from local mobile audio demo
/// to physical ESP32/IoT lighthouse controller hardware.
enum SirenTransportMode {
  localMobileDemo,
  esp32IoTPreview,
}

/// Manual administrator action record for operational transparency.
class SirenAuditEntry {
  const SirenAuditEntry({
    required this.timestamp,
    required this.actor,
    required this.message,
    this.isEmergency = false,
  });

  final DateTime timestamp;
  final String actor;
  final String message;
  final bool isEmergency;

  String get formattedTime {
    final hh = timestamp.hour.toString().padLeft(2, '0');
    final mm = timestamp.minute.toString().padLeft(2, '0');
    final ss = timestamp.second.toString().padLeft(2, '0');
    return '$hh:$mm:$ss';
  }
}

/// Immutable snapshot of lighthouse system & siren status rendered in the UI.
class SirenSystemSnapshot {
  const SirenSystemSnapshot({
    required this.stationName,
    required this.systemOnline,
    required this.playbackStatus,
    required this.selectedSiren,
    required this.activeSiren,
    required this.volume,
    required this.repeatEnabled,
    required this.transportMode,
    required this.esp32Endpoint,
    required this.auditLog,
    this.lastError,
  });

  final String stationName;
  final bool systemOnline;
  final PlaybackStatus playbackStatus;
  final SirenSpec selectedSiren;
  final SirenSpec? activeSiren;
  final double volume;
  final bool repeatEnabled;
  final SirenTransportMode transportMode;
  final String esp32Endpoint;
  final List<SirenAuditEntry> auditLog;
  final String? lastError;

  bool get isSirenOn => playbackStatus == PlaybackStatus.playing;
  bool get isSirenPaused => playbackStatus == PlaybackStatus.paused;
  bool get isSirenOff => playbackStatus == PlaybackStatus.off;

  String get statusLabel {
    switch (playbackStatus) {
      case PlaybackStatus.playing:
        return 'ON';
      case PlaybackStatus.paused:
        return 'PAUSED';
      case PlaybackStatus.off:
        return 'OFF';
    }
  }
}
