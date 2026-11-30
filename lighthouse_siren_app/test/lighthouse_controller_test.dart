import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lighthouse_siren_control/controllers/lighthouse_controller.dart';
import 'package:lighthouse_siren_control/models/siren_type.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUpAll(() {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(
      const MethodChannel('xyz.luan/audioplayers.global'),
      (call) async => null,
    );
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(
      const MethodChannel('xyz.luan/audioplayers'),
      (call) async => null,
    );
  });

  tearDownAll(() {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(
      const MethodChannel('xyz.luan/audioplayers.global'),
      null,
    );
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(
      const MethodChannel('xyz.luan/audioplayers'),
      null,
    );
  });

  group('LighthouseController Safety & Protocol Tests', () {
    test('1. Initial condition must always be NORMAL and beacon OFF', () {
      final controller = LighthouseController(
        initialServerUrl: 'ws://127.0.0.1:9999/ws/lighthouse',
        autoConnect: false,
      );

      expect(controller.status, equals(LighthouseStatus.normal));
      expect(controller.isSirenActive, isFalse);
      expect(controller.deviceId, equals('LIGHTHOUSE_001'));

      controller.dispose();
    });

    test('2. fromString resolves all 5 supported audio types accurately', () {
      expect(SirenSpec.fromString('long_blast').type, equals(SirenType.longBlast));
      expect(SirenSpec.fromString('short_blast').type, equals(SirenType.shortBlast));
      expect(SirenSpec.fromString('double_blast').type, equals(SirenType.doubleBlast));
      expect(SirenSpec.fromString('triple_blast').type, equals(SirenType.tripleBlast));
      expect(SirenSpec.fromString('emergency_warning').type, equals(SirenType.emergencyWarning));
      expect(SirenSpec.fromString('CMD_LONG_BLAST').type, equals(SirenType.longBlast));
    });

    test('3. Stop command halts playback and resets status to NORMAL', () async {
      final controller = LighthouseController(
        initialServerUrl: 'ws://127.0.0.1:9999/ws/lighthouse',
        autoConnect: false,
      );

      // Simulate local emergency stop
      await controller.localEmergencyStop();
      expect(controller.status, equals(LighthouseStatus.normal));
      expect(controller.isSirenActive, isFalse);

      controller.dispose();
    });

    test('4. Volume control adjusts and clamps volume within 0.0 to 1.0', () async {
      final controller = LighthouseController(
        initialServerUrl: 'ws://127.0.0.1:9999/ws/lighthouse',
        autoConnect: false,
      );

      expect(controller.volume, equals(0.85));

      await controller.setVolume(0.5);
      expect(controller.volume, equals(0.5));

      // Test clamping
      await controller.setVolume(1.5);
      expect(controller.volume, equals(1.0));

      await controller.setVolume(-0.2);
      expect(controller.volume, equals(0.0));

      controller.dispose();
    });
  });
}
