import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:flutter/foundation.dart';

/// Incoming command parsed from CycloSafe FastAPI backend.
class LighthouseCommand {
  const LighthouseCommand({
    required this.action,
    this.sirenType,
    this.deviceId,
    this.timestamp,
    this.raw = const {},
  });

  final String action; // 'ACTIVATE', 'STOP'
  final String? sirenType; // 'emergency_warning', 'long_blast', etc.
  final String? deviceId;
  final String? timestamp;
  final Map<String, dynamic> raw;

  factory LighthouseCommand.fromJson(Map<String, dynamic> json) {
    return LighthouseCommand(
      action: (json['action'] ?? json['command'] ?? 'UNKNOWN').toString().toUpperCase(),
      sirenType: json['siren_type']?.toString(),
      deviceId: json['device_id']?.toString(),
      timestamp: json['timestamp']?.toString(),
      raw: json,
    );
  }
}

/// WebSocket client managing communication between Digital Lighthouse and FastAPI.
class LighthouseWebSocketClient {
  LighthouseWebSocketClient({
    this.serverUrl = 'ws://172.16.14.60:8001/ws/lighthouse',
    this.deviceId = 'LIGHTHOUSE_001',
    this.onConnectionChanged,
    this.onCommand,
  });

  String serverUrl;
  final String deviceId;
  final void Function(bool isConnected)? onConnectionChanged;
  final void Function(LighthouseCommand command)? onCommand;

  WebSocket? _socket;
  Timer? _reconnectTimer;
  Timer? _heartbeatTimer;
  bool _isConnected = false;
  bool _isDisposed = false;

  bool get isConnected => _isConnected;

  void updateServerUrl(String newUrl) {
    if (serverUrl == newUrl) return;
    serverUrl = newUrl;
    disconnect();
    connect();
  }

  Future<void> connect() async {
    if (_isDisposed) return;
    _reconnectTimer?.cancel();

    try {
      final uri = Uri.parse('$serverUrl?device_id=$deviceId');
      debugPrint('[Lighthouse WS] Connecting to: $uri');

      _socket = await WebSocket.connect(
        uri.toString(),
      ).timeout(const Duration(seconds: 5));

      _isConnected = true;
      onConnectionChanged?.call(true);
      debugPrint('[Lighthouse WS] Connected to CycloSafe backend.');

      // Send initial device registration
      _sendJson({
        'type': 'REGISTER',
        'device_id': deviceId,
        'status': 'NORMAL',
        'client': 'Flutter Digital Lighthouse',
        'timestamp': DateTime.now().toUtc().toIso8601String(),
      });

      // Start periodic heartbeat
      _startHeartbeat();

      // Listen for incoming server frames
      _socket!.listen(
        _onDataReceived,
        onError: _onError,
        onDone: _onDisconnected,
        cancelOnError: true,
      );
    } catch (e) {
      debugPrint('[Lighthouse WS] Connection failed: $e');
      _onDisconnected();
    }
  }

  void _onDataReceived(dynamic data) {
    try {
      final text = data.toString();
      final Map<String, dynamic> jsonMap = jsonDecode(text) as Map<String, dynamic>;
      debugPrint('[Lighthouse WS] Received frame: $jsonMap');

      final action = (jsonMap['action'] ?? jsonMap['type'] ?? '').toString().toUpperCase();
      if (action == 'PONG') {
        return;
      }

      if (action == 'ACTIVATE' || action == 'STOP') {
        final cmd = LighthouseCommand.fromJson(jsonMap);
        onCommand?.call(cmd);
      }
    } catch (e) {
      debugPrint('[Lighthouse WS] Parse error on incoming frame: $e');
    }
  }

  void _onError(dynamic error) {
    debugPrint('[Lighthouse WS] Socket error: $error');
    _onDisconnected();
  }

  void _onDisconnected() {
    if (!_isConnected && _reconnectTimer != null && _reconnectTimer!.isActive) {
      return;
    }
    _isConnected = false;
    _heartbeatTimer?.cancel();
    onConnectionChanged?.call(false);

    try {
      _socket?.close();
    } catch (_) {}
    _socket = null;

    if (!_isDisposed) {
      debugPrint('[Lighthouse WS] Disconnected. Reconnecting in 3s...');
      _reconnectTimer?.cancel();
      _reconnectTimer = Timer(const Duration(seconds: 3), () {
        if (!_isDisposed) connect();
      });
    }
  }

  void _startHeartbeat() {
    _heartbeatTimer?.cancel();
    _heartbeatTimer = Timer.periodic(const Duration(seconds: 15), (_) {
      if (_isConnected && _socket != null) {
        _sendJson({
          'type': 'HEARTBEAT',
          'device_id': deviceId,
          'timestamp': DateTime.now().toUtc().toIso8601String(),
        });
      }
    });
  }

  /// Sends acknowledgement of command execution back to the CycloSafe backend.
  void sendAck({
    required String action,
    required String status,
    String? sirenType,
  }) {
    _sendJson({
      'type': 'ACK',
      'action': action,
      'device_id': deviceId,
      'status': status,
      if (sirenType != null) 'siren_type': sirenType,
      'timestamp': DateTime.now().toUtc().toIso8601String(),
    });
  }

  void _sendJson(Map<String, dynamic> map) {
    if (!_isConnected || _socket == null) return;
    try {
      _socket!.add(jsonEncode(map));
    } catch (e) {
      debugPrint('[Lighthouse WS] Failed to send JSON: $e');
    }
  }

  void disconnect() {
    _reconnectTimer?.cancel();
    _heartbeatTimer?.cancel();
    _isConnected = false;
    try {
      _socket?.close();
    } catch (_) {}
    _socket = null;
    onConnectionChanged?.call(false);
  }

  void dispose() {
    _isDisposed = true;
    disconnect();
  }
}
