import 'dart:async';
import 'package:audioplayers/audioplayers.dart';

import '../models/siren_type.dart';

/// Abstraction for executing manual lighthouse siren commands.
///
/// Initial demonstration uses [LocalAudioSirenTransport] (`audioplayers`).
/// Future physical deployments can swap in [Esp32IoTSirenTransport] over HTTP,
/// WebSocket, or MQTT without modifying dashboard or safety controller logic.
abstract class SirenTransport {
  Stream<void> get onPlaybackCompleted;

  Future<void> play(
    SirenSpec siren, {
    required double volume,
    required bool repeat,
  });

  Future<void> resume();
  Future<void> pause();
  Future<void> stop();
  Future<void> setVolume(double volume);
  Future<void> setRepeat(bool repeat);
  Future<void> dispose();
}

/// Mobile demonstration transport backed by `audioplayers` local WAV assets.
class LocalAudioSirenTransport implements SirenTransport {
  LocalAudioSirenTransport({AudioPlayer? player})
      : _player = player ?? AudioPlayer();

  final AudioPlayer _player;

  @override
  Stream<void> get onPlaybackCompleted => _player.onPlayerComplete;

  @override
  Future<void> play(
    SirenSpec siren, {
    required double volume,
    required bool repeat,
  }) async {
    await _player.setReleaseMode(repeat ? ReleaseMode.loop : ReleaseMode.stop);
    await _player.setVolume(volume.clamp(0.0, 1.0));
    await _player.play(AssetSource(siren.assetPath));
  }

  @override
  Future<void> resume() async {
    await _player.resume();
  }

  @override
  Future<void> pause() async {
    await _player.pause();
  }

  @override
  Future<void> stop() async {
    await _player.stop();
  }

  @override
  Future<void> setVolume(double volume) async {
    await _player.setVolume(volume.clamp(0.0, 1.0));
  }

  @override
  Future<void> setRepeat(bool repeat) async {
    await _player.setReleaseMode(repeat ? ReleaseMode.loop : ReleaseMode.stop);
  }

  @override
  Future<void> dispose() async {
    await _player.dispose();
  }
}

/// Architecture scaffold for future ESP32 / IoT hardware relay & horn actuation.
///
/// Builds explicit manual-only command payloads ready to dispatch to an ESP32
/// REST/WebSocket endpoint (e.g., `POST http://<esp32-ip>/api/siren/command`).
class Esp32IoTSirenTransport implements SirenTransport {
  Esp32IoTSirenTransport({
    required this.baseUrl,
    this.deviceId = 'ESP32_LIGHTHOUSE_01',
  });

  final String baseUrl;
  final String deviceId;

  final StreamController<void> _completedController =
      StreamController<void>.broadcast();

  /// Constructs standardized JSON telemetry payload for ESP32 firmware.
  Map<String, dynamic> buildCommandPayload({
    required String action,
    SirenSpec? siren,
    double? volume,
    bool? repeat,
  }) {
    return {
      'device_id': deviceId,
      'action': action,
      if (siren != null) 'command': siren.esp32Command,
      if (volume != null) 'volume_percent': (volume.clamp(0.0, 1.0) * 100).round(),
      if (repeat != null) 'repeat': repeat,
      'manual_admin_only': true,
      'timestamp_utc': DateTime.now().toUtc().toIso8601String(),
    };
  }

  @override
  Stream<void> get onPlaybackCompleted => _completedController.stream;

  @override
  Future<void> play(
    SirenSpec siren, {
    required double volume,
    required bool repeat,
  }) async {
    buildCommandPayload(action: 'PLAY', siren: siren, volume: volume, repeat: repeat);
    throw UnsupportedError(
      'ESP32 hardware endpoint ($baseUrl) not connected in mobile demo mode. Use Local Mobile Audio transport.',
    );
  }

  @override
  Future<void> resume() async {
    buildCommandPayload(action: 'RESUME');
    throw UnsupportedError('ESP32 hardware endpoint ($baseUrl) not connected in demo mode.');
  }

  @override
  Future<void> pause() async {
    buildCommandPayload(action: 'PAUSE');
  }

  @override
  Future<void> stop() async {
    buildCommandPayload(action: 'STOP');
  }

  @override
  Future<void> setVolume(double volume) async {
    buildCommandPayload(action: 'SET_VOLUME', volume: volume);
  }

  @override
  Future<void> setRepeat(bool repeat) async {
    buildCommandPayload(action: 'SET_REPEAT', repeat: repeat);
  }

  @override
  Future<void> dispose() async {
    await _completedController.close();
  }
}
