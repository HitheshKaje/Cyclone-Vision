import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:lighthouse_siren_control/controllers/siren_controller.dart';
import 'package:lighthouse_siren_control/models/siren_state.dart';
import 'package:lighthouse_siren_control/models/siren_type.dart';
import 'package:lighthouse_siren_control/services/auth_service.dart';
import 'package:lighthouse_siren_control/services/siren_transport.dart';

class FakeSirenTransport implements SirenTransport {
  final StreamController<void> _completedController =
      StreamController<void>.broadcast();

  final List<String> calls = <String>[];
  SirenSpec? lastPlayedSiren;
  double? lastVolume;
  bool? lastRepeat;

  @override
  Stream<void> get onPlaybackCompleted => _completedController.stream;

  void emitCompleted() {
    _completedController.add(null);
  }

  @override
  Future<void> play(
    SirenSpec siren, {
    required double volume,
    required bool repeat,
  }) async {
    calls.add('play:${siren.type.name}');
    lastPlayedSiren = siren;
    lastVolume = volume;
    lastRepeat = repeat;
  }

  @override
  Future<void> resume() async {
    calls.add('resume');
  }

  @override
  Future<void> pause() async {
    calls.add('pause');
  }

  @override
  Future<void> stop() async {
    calls.add('stop');
  }

  @override
  Future<void> setVolume(double volume) async {
    calls.add('volume:${volume.toStringAsFixed(2)}');
    lastVolume = volume;
  }

  @override
  Future<void> setRepeat(bool repeat) async {
    calls.add('repeat:$repeat');
    lastRepeat = repeat;
  }

  @override
  Future<void> dispose() async {
    calls.add('dispose');
    await _completedController.close();
  }
}

void main() {
  group('SirenController safety and playback rules', () {
    late FakeSirenTransport transport;
    late SirenController controller;

    setUp(() {
      transport = FakeSirenTransport();
      controller = SirenController(
        authService: DemoAdminAuthService(),
        transport: transport,
      );
    });

    tearDown(() {
      controller.dispose();
    });

    test('never activates any siren before login or automatically', () async {
      expect(controller.isAuthenticated, isFalse);
      expect(controller.snapshot.isSirenOff, isTrue);
      expect(transport.calls, isEmpty);

      await expectLater(
        controller.activateSelectedSiren(confirmedEmergency: true),
        throwsStateError,
      );

      expect(controller.snapshot.isSirenOff, isTrue);
      expect(transport.calls, isEmpty);
    });

    test('rejects invalid credentials and keeps controls locked', () async {
      final bool ok = await controller.login(
        username: 'invalid',
        password: 'wrong',
      );

      expect(ok, isFalse);
      expect(controller.isAuthenticated, isFalse);
      expect(controller.authError, isNotNull);
      expect(transport.calls, isEmpty);
    });

    test('authenticates valid admin without auto-playing siren', () async {
      final bool ok = await controller.login(
        username: 'admin',
        password: 'Lighthouse@2026',
      );

      expect(ok, isTrue);
      expect(controller.isAuthenticated, isTrue);
      expect(controller.snapshot.isSirenOff, isTrue);
      expect(transport.calls, isEmpty);
    });

    test('selecting different sirens never auto-plays and stops active siren',
        () async {
      await controller.login(
        username: 'admin',
        password: 'Lighthouse@2026',
      );

      await controller.selectSiren(SirenSpec.byType(SirenType.shortBlast));
      expect(controller.snapshot.selectedSiren.type, SirenType.shortBlast);
      expect(controller.snapshot.isSirenOff, isTrue);
      expect(transport.calls, isEmpty);

      await controller.activateSelectedSiren();
      expect(controller.snapshot.isSirenOn, isTrue);
      expect(transport.calls, <String>['play:shortBlast']);

      await controller.selectSiren(SirenSpec.byType(SirenType.doubleBlast));
      expect(controller.snapshot.selectedSiren.type, SirenType.doubleBlast);
      expect(controller.snapshot.isSirenOff, isTrue);
      expect(transport.calls, <String>['play:shortBlast', 'stop']);
    });

    test('requires manual confirmation for Emergency Warning', () async {
      await controller.login(
        username: 'admin',
        password: 'Lighthouse@2026',
      );

      await controller.selectSiren(
        SirenSpec.byType(SirenType.emergencyWarning),
      );
      expect(controller.requiresManualConfirmationBeforePlay, isTrue);

      await expectLater(
        controller.activateSelectedSiren(confirmedEmergency: false),
        throwsStateError,
      );
      expect(controller.snapshot.isSirenOff, isTrue);
      expect(transport.calls, isEmpty);

      await controller.activateSelectedSiren(confirmedEmergency: true);
      expect(controller.snapshot.isSirenOn, isTrue);
      expect(controller.snapshot.activeSiren?.type, SirenType.emergencyWarning);
      expect(transport.calls, <String>['play:emergencyWarning']);
    });

    test('supports PLAY, PAUSE, RESUME, STOP, VOLUME, REPEAT and completion',
        () async {
      await controller.login(
        username: 'keeper',
        password: 'Coast@2026',
      );

      await controller.setVolume(0.55);
      await controller.setRepeat(true);
      await controller.selectSiren(SirenSpec.byType(SirenType.tripleBlast));
      await controller.activateSelectedSiren();

      expect(controller.snapshot.playbackStatus, PlaybackStatus.playing);
      expect(controller.snapshot.volume, 0.55);
      expect(controller.snapshot.repeatEnabled, isTrue);
      expect(transport.lastVolume, 0.55);
      expect(transport.lastRepeat, isTrue);

      await controller.pauseSiren();
      expect(controller.snapshot.playbackStatus, PlaybackStatus.paused);
      expect(controller.snapshot.isSirenPaused, isTrue);

      await controller.activateSelectedSiren();
      expect(controller.snapshot.playbackStatus, PlaybackStatus.playing);
      expect(transport.calls.contains('resume'), isTrue);

      await controller.setRepeat(false);
      transport.emitCompleted();
      await Future<void>.delayed(Duration.zero);
      expect(controller.snapshot.playbackStatus, PlaybackStatus.off);
      expect(controller.snapshot.activeSiren, isNull);
    });

    test('logout immediately stops active siren', () async {
      await controller.login(
        username: 'admin',
        password: 'Lighthouse@2026',
      );
      await controller.activateSelectedSiren();
      expect(controller.snapshot.isSirenOn, isTrue);

      await controller.logout();
      expect(controller.isAuthenticated, isFalse);
      expect(controller.snapshot.isSirenOff, isTrue);
      expect(transport.calls.last, 'stop');
    });
  });

  group('Esp32IoTSirenTransport command payload', () {
    test('builds valid JSON-ready command payloads for IoT bridge', () {
      final Esp32IoTSirenTransport iotTransport = Esp32IoTSirenTransport(
        baseUrl: 'http://192.168.4.1/api/siren',
      );

      final Map<String, dynamic> payload = iotTransport.buildCommandPayload(
        action: 'PLAY',
        siren: SirenSpec.byType(SirenType.emergencyWarning),
        volume: 0.9,
        repeat: true,
      );

      expect(payload['device_id'], 'ESP32_LIGHTHOUSE_01');
      expect(payload['action'], 'PLAY');
      expect(payload['command'], 'CMD_EMERGENCY_WARNING');
      expect(payload['volume_percent'], 90);
      expect(payload['repeat'], isTrue);
      expect(payload['manual_admin_only'], isTrue);
    });
  });
}
