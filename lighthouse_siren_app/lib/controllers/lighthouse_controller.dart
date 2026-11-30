import 'dart:async';
import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/foundation.dart';

import '../models/siren_type.dart';
import '../services/lighthouse_websocket_client.dart';

/// Operational status of the Digital Lighthouse unit.
enum LighthouseStatus {
  normal,
  sirenActive,
}

/// Central controller managing Digital Lighthouse state, audio actuation, and WebSocket synchronization.
class LighthouseController extends ChangeNotifier {
  LighthouseController({
    String initialServerUrl = 'ws://172.16.14.60:8001/ws/lighthouse',
    String deviceId = 'LIGHTHOUSE_001',
    bool autoConnect = true,
    AudioPlayer? player,
  })  : _serverUrl = initialServerUrl,
        _deviceId = deviceId,
        _player = player ?? AudioPlayer() {
    _init(autoConnect);
  }

  final String _deviceId;
  String _serverUrl;
  final AudioPlayer _player;
  late final LighthouseWebSocketClient _wsClient;

  bool _isDisposed = false;
  LighthouseStatus _status = LighthouseStatus.normal;
  SirenSpec _activeSiren = SirenSpec.byType(SirenType.emergencyWarning);
  bool _isConnected = false;
  String? _lastCommandNotice;
  double _volume = 0.85;

  LighthouseStatus get status => _status;
  bool get isSirenActive => _status == LighthouseStatus.sirenActive;
  SirenSpec get activeSiren => _activeSiren;
  bool get isConnected => _isConnected;
  String get serverUrl => _serverUrl;
  String get deviceId => _deviceId;
  String? get lastCommandNotice => _lastCommandNotice;
  double get volume => _volume;

  /// Adjusts the lighthouse siren output volume (0.0 to 1.0).
  Future<void> setVolume(double value) async {
    _volume = value.clamp(0.0, 1.0);
    try {
      await _player.setVolume(_volume);
    } catch (e) {
      debugPrint('[LighthouseController] Volume adjustment error: $e');
    }
    notifyListeners();
  }

  void _init(bool autoConnect) {
    _wsClient = LighthouseWebSocketClient(
      serverUrl: _serverUrl,
      deviceId: _deviceId,
      onConnectionChanged: _onConnectionChanged,
      onCommand: _onCommandReceived,
    );

    if (autoConnect) {
      _wsClient.connect();
    }
  }

  void _onConnectionChanged(bool connected) {
    if (_isDisposed) return;
    _isConnected = connected;
    notifyListeners();
  }

  void updateServerUrl(String newUrl) {
    if (_serverUrl == newUrl.trim()) return;
    _serverUrl = newUrl.trim();
    _wsClient.updateServerUrl(_serverUrl);
    notifyListeners();
  }

  /// Handles incoming commands dispatched from the CycloSafe admin dashboard.
  void _onCommandReceived(LighthouseCommand command) {
    debugPrint('[LighthouseController] Processing remote command: ${command.action}');

    if (command.action == 'ACTIVATE') {
      _handleActivateCommand(command);
    } else if (command.action == 'STOP') {
      _handleStopCommand(command);
    }
  }

  Future<void> _handleActivateCommand(LighthouseCommand command) async {
    // Resolve requested siren type from catalog of 5 supported patterns
    final requestedSpec = SirenSpec.fromString(command.sirenType);
    _activeSiren = requestedSpec;
    _status = LighthouseStatus.sirenActive;
    _lastCommandNotice = 'Command received: Activate ${_activeSiren.label}';

    try {
      // Loop the audio continuously until explicit STOP command
      await _player.setReleaseMode(ReleaseMode.loop);
      await _player.setVolume(_volume);
      await _player.stop();
      await _player.play(AssetSource(requestedSpec.assetPath));
      debugPrint('[LighthouseController] Playing ${_activeSiren.assetPath} in loop mode.');
    } catch (e) {
      debugPrint('[LighthouseController] Audio playback error: $e');
    }

    // Transmit execution acknowledgement back to dashboard
    _wsClient.sendAck(
      action: 'ACTIVATE',
      status: 'SIREN_ACTIVE',
      sirenType: requestedSpec.label,
    );

    notifyListeners();
  }

  Future<void> _handleStopCommand(LighthouseCommand? command) async {
    _status = LighthouseStatus.normal;
    _lastCommandNotice = 'Command received: STOP SIREN';

    try {
      await _player.stop();
      debugPrint('[LighthouseController] Audio playback halted.');
    } catch (e) {
      debugPrint('[LighthouseController] Audio stop error: $e');
    }

    // Transmit STOP acknowledgement back to dashboard
    _wsClient.sendAck(
      action: 'STOP',
      status: 'NORMAL',
    );

    notifyListeners();
  }

  /// Local failsafe stop triggered directly on mobile unit.
  Future<void> localEmergencyStop() async {
    await _handleStopCommand(null);
  }

  /// Local demonstration trigger for offline preview / testing.
  Future<void> simulateRemoteActivation([SirenType type = SirenType.emergencyWarning]) async {
    final spec = SirenSpec.byType(type);
    await _handleActivateCommand(LighthouseCommand(
      action: 'ACTIVATE',
      sirenType: spec.label,
      deviceId: _deviceId,
    ));
  }

  @override
  void dispose() {
    _isDisposed = true;
    _wsClient.dispose();
    _player.dispose();
    super.dispose();
  }
}
