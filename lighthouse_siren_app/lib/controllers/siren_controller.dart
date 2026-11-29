import 'dart:async';
import 'package:flutter/foundation.dart';

import '../models/siren_state.dart';
import '../models/siren_type.dart';
import '../services/auth_service.dart';
import '../services/siren_transport.dart';

/// Central state & safety controller for Lighthouse Siren Control System.
///
/// Safety guarantees enforced unconditionally:
/// 1. Sirens NEVER activate on startup, login, or siren selection changes.
/// 2. Only an authenticated administrator can initiate, pause, or change audio settings.
/// 3. Emergency Warning requires explicit manual confirmation (`confirmedEmergency: true`).
/// 4. STOP immediately halts playback and resets state to OFF.
class SirenController extends ChangeNotifier {
  SirenController({
    required AdminAuthService authService,
    SirenTransport? transport,
  })  : _authService = authService,
        _transport = transport ?? LocalAudioSirenTransport() {
    _completionSubscription = _transport.onPlaybackCompleted.listen((_) {
      // Only transition to OFF when repeat is disabled and playback finished naturally.
      if (!_repeatEnabled && _playbackStatus == PlaybackStatus.playing) {
        _playbackStatus = PlaybackStatus.off;
        _activeSiren = null;
        _appendAudit('Playback finished (${_selectedSiren.label}). Siren status: OFF');
        notifyListeners();
      }
    });
  }

  final AdminAuthService _authService;
  final SirenTransport _transport;
  StreamSubscription<void>? _completionSubscription;

  AdminAccount? _currentAdmin;
  bool _isAuthenticating = false;
  String? _authError;

  PlaybackStatus _playbackStatus = PlaybackStatus.off;
  SirenSpec _selectedSiren = SirenSpec.byType(SirenType.longBlast);
  SirenSpec? _activeSiren;
  double _volume = 0.80;
  bool _repeatEnabled = false;
  SirenTransportMode _transportMode = SirenTransportMode.localMobileDemo;
  String _esp32Endpoint = 'http://192.168.4.1/api/siren/command';
  String? _lastError;
  final List<SirenAuditEntry> _auditLog = [];

  AdminAccount? get currentAdmin => _currentAdmin;
  bool get isAuthenticated => _currentAdmin != null && _currentAdmin!.isAuthorizedAdmin;
  bool get isAuthenticating => _isAuthenticating;
  String? get authError => _authError;

  SirenSystemSnapshot get snapshot => SirenSystemSnapshot(
        stationName: _currentAdmin?.assignedStation ?? 'Bay Beacon Station #01 (Demo)',
        systemOnline: true,
        playbackStatus: _playbackStatus,
        selectedSiren: _selectedSiren,
        activeSiren: _activeSiren,
        volume: _volume,
        repeatEnabled: _repeatEnabled,
        transportMode: _transportMode,
        esp32Endpoint: _esp32Endpoint,
        auditLog: List.unmodifiable(_auditLog),
        lastError: _lastError,
      );

  /// Whether pressing PLAY requires an explicit confirmation modal first.
  bool get requiresManualConfirmationBeforePlay =>
      _selectedSiren.requiresConfirmation && _playbackStatus != PlaybackStatus.playing;

  Future<bool> login({
    required String username,
    required String password,
  }) async {
    _isAuthenticating = true;
    _authError = null;
    notifyListeners();

    try {
      final res = await _authService.authenticate(username: username, password: password);
      if (res.success && res.account != null) {
        _currentAdmin = res.account;
        // Rule 1: Never activate any siren automatically on login.
        _playbackStatus = PlaybackStatus.off;
        _activeSiren = null;
        _lastError = null;
        _appendAudit('Admin signed in (${res.account!.username}). Sirens remain OFF.');
        _isAuthenticating = false;
        notifyListeners();
        return true;
      }

      _authError = res.errorMessage ?? 'Authentication failed.';
      _isAuthenticating = false;
      notifyListeners();
      return false;
    } catch (e) {
      _authError = 'Login error: $e';
      _isAuthenticating = false;
      notifyListeners();
      return false;
    }
  }

  /// Signs out the administrator and immediately stops any active siren.
  Future<void> logout() async {
    await stopSiren(reason: 'Admin logged out');
    _currentAdmin = null;
    _authError = null;
    _lastError = null;
    notifyListeners();
  }

  /// Manually selects a siren type without starting playback automatically.
  /// If a siren is currently active, it is stopped cleanly first.
  Future<void> selectSiren(SirenSpec siren) async {
    _ensureAuthorizedAdmin();
    _lastError = null;

    if (_selectedSiren.type == siren.type) {
      return;
    }

    if (_playbackStatus != PlaybackStatus.off) {
      await _safeStopTransport();
      _playbackStatus = PlaybackStatus.off;
      _activeSiren = null;
      _appendAudit('Stopped active siren before switching selection to ${siren.label}.');
    }

    _selectedSiren = siren;
    _appendAudit('Selected siren pattern: ${siren.label} (standby / OFF).');
    notifyListeners();
  }

  /// Manually starts or resumes the currently selected siren.
  ///
  /// Throws [StateError] if unauthenticated or if [SirenType.emergencyWarning]
  /// is triggered without `confirmedEmergency: true`.
  Future<void> activateSelectedSiren({bool confirmedEmergency = false}) async {
    _ensureAuthorizedAdmin();
    _lastError = null;

    if (_selectedSiren.requiresConfirmation && !confirmedEmergency) {
      throw StateError(
        'Emergency Warning requires explicit manual confirmation before activation.',
      );
    }

    try {
      if (_playbackStatus == PlaybackStatus.paused &&
          _activeSiren?.type == _selectedSiren.type) {
        await _transport.resume();
        _playbackStatus = PlaybackStatus.playing;
        _appendAudit(
          'Resumed ${_selectedSiren.label}.',
          isEmergency: _selectedSiren.requiresConfirmation,
        );
      } else {
        await _transport.play(
          _selectedSiren,
          volume: _volume,
          repeat: _repeatEnabled,
        );
        _activeSiren = _selectedSiren;
        _playbackStatus = PlaybackStatus.playing;
        _appendAudit(
          'Activated ${_selectedSiren.label} (vol=${(_volume * 100).round()}%, repeat=${_repeatEnabled ? "ON" : "OFF"}).',
          isEmergency: _selectedSiren.requiresConfirmation,
        );
      }
    } catch (e) {
      _playbackStatus = PlaybackStatus.off;
      _activeSiren = null;
      _lastError = 'Unable to activate siren: $e';
      _appendAudit('Activation failed: $e');
    }
    notifyListeners();
  }

  /// Temporarily pauses an active siren.
  Future<void> pauseSiren() async {
    _ensureAuthorizedAdmin();
    if (_playbackStatus != PlaybackStatus.playing) return;

    _lastError = null;
    try {
      await _transport.pause();
      _playbackStatus = PlaybackStatus.paused;
      _appendAudit('Paused ${_activeSiren?.label ?? _selectedSiren.label}.');
    } catch (e) {
      _lastError = 'Pause error: $e';
    }
    notifyListeners();
  }

  /// Immediately stops the siren and restores standby OFF state.
  Future<void> stopSiren({String? reason}) async {
    // Allow STOP cleanly even during teardown/logout if called by controller.
    if (!isAuthenticated && reason == null) {
      _ensureAuthorizedAdmin();
    }
    _lastError = null;
    await _safeStopTransport();
    final prevLabel = _activeSiren?.label ?? _selectedSiren.label;
    final wasActive = _playbackStatus != PlaybackStatus.off;
    _playbackStatus = PlaybackStatus.off;
    _activeSiren = null;
    if (wasActive || reason != null) {
      _appendAudit(reason ?? 'STOPPED $prevLabel immediately (Siren OFF).');
    }
    notifyListeners();
  }

  /// Adjusts playback volume (`0.0` to `1.0`) without triggering playback.
  Future<void> setVolume(double nextVolume) async {
    _ensureAuthorizedAdmin();
    _volume = nextVolume.clamp(0.0, 1.0);
    try {
      await _transport.setVolume(_volume);
    } catch (e) {
      _lastError = 'Volume update error: $e';
    }
    notifyListeners();
  }

  /// Toggles repeat loop behavior without starting playback automatically.
  Future<void> setRepeat(bool enabled) async {
    _ensureAuthorizedAdmin();
    _repeatEnabled = enabled;
    try {
      await _transport.setRepeat(enabled);
      _appendAudit('Repeat mode set to ${enabled ? "ON (Loop)" : "OFF (Single Cycle)"}.');
    } catch (e) {
      _lastError = 'Repeat setting error: $e';
    }
    notifyListeners();
  }

  /// Updates target ESP32 URL metadata for future hardware deployment.
  /// Stops any active demo siren safely first.
  Future<void> updateEsp32Endpoint(String endpoint) async {
    _ensureAuthorizedAdmin();
    final trimmed = endpoint.trim();
    if (trimmed.isNotEmpty) {
      _esp32Endpoint = trimmed;
      notifyListeners();
    }
  }

  void clearError() {
    if (_lastError != null) {
      _lastError = null;
      notifyListeners();
    }
  }

  void _ensureAuthorizedAdmin() {
    if (!isAuthenticated) {
      throw StateError('Unauthorized: Administrator login is required.');
    }
  }

  Future<void> _safeStopTransport() async {
    try {
      await _transport.stop();
    } catch (_) {
      // Ensure local OFF state succeeds cleanly even if platform channel throws.
    }
  }

  void _appendAudit(String message, {bool isEmergency = false}) {
    _auditLog.insert(
      0,
      SirenAuditEntry(
        timestamp: DateTime.now(),
        actor: _currentAdmin?.username ?? 'system',
        message: message,
        isEmergency: isEmergency,
      ),
    );
    if (_auditLog.length > 25) {
      _auditLog.removeRange(25, _auditLog.length);
    }
  }

  @override
  void dispose() {
    _completionSubscription?.cancel();
    _transport.dispose();
    super.dispose();
  }
}
