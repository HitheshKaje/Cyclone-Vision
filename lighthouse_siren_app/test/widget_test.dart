import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lighthouse_siren_control/controllers/siren_controller.dart';
import 'package:lighthouse_siren_control/main.dart';
import 'package:lighthouse_siren_control/models/siren_type.dart';
import 'package:lighthouse_siren_control/services/auth_service.dart';
import 'package:lighthouse_siren_control/services/siren_transport.dart';

class _WidgetFakeTransport implements SirenTransport {
  final StreamController<void> _completed = StreamController<void>.broadcast();
  final List<String> calls = <String>[];

  @override
  Stream<void> get onPlaybackCompleted => _completed.stream;

  @override
  Future<void> play(
    SirenSpec siren, {
    required double volume,
    required bool repeat,
  }) async {
    calls.add('play:${siren.type.name}');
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
    calls.add('volume');
  }

  @override
  Future<void> setRepeat(bool repeat) async {
    calls.add('repeat:$repeat');
  }

  @override
  Future<void> dispose() async {
    await _completed.close();
  }
}

void main() {
  testWidgets(
      'admin login, manual playback, emergency confirmation, and prominent stop',
      (WidgetTester tester) async {
    final _WidgetFakeTransport transport = _WidgetFakeTransport();
    final SirenController controller = SirenController(
      authService: DemoAdminAuthService(),
      transport: transport,
    );

    await tester.pumpWidget(LighthouseSirenApp(controller: controller));

    // Starts locked on Admin Login screen with no siren playback.
    expect(find.text('Lighthouse Siren Control System'), findsOneWidget);
    expect(find.byKey(const Key('btn_admin_login')), findsOneWidget);
    expect(transport.calls, isEmpty);

    // Invalid login stays blocked.
    await tester.enterText(
      find.byKey(const Key('field_admin_username')),
      'intruder',
    );
    await tester.enterText(
      find.byKey(const Key('field_admin_password')),
      'badpass',
    );
    await tester.ensureVisible(find.byKey(const Key('btn_admin_login')));
    await tester.tap(find.byKey(const Key('btn_admin_login')));
    await tester.pumpAndSettle();

    expect(find.byKey(const Key('btn_admin_login')), findsOneWidget);
    expect(find.byKey(const Key('btn_emergency_stop_bar')), findsNothing);

    // Valid administrator login opens dashboard in OFF standby state.
    await tester.enterText(
      find.byKey(const Key('field_admin_username')),
      'admin',
    );
    await tester.enterText(
      find.byKey(const Key('field_admin_password')),
      'Lighthouse@2026',
    );
    await tester.ensureVisible(find.byKey(const Key('btn_admin_login')));
    await tester.tap(find.byKey(const Key('btn_admin_login')));
    await tester.pumpAndSettle();

    expect(find.text('SIREN STATUS: OFF'), findsOneWidget);
    expect(find.byKey(const Key('btn_emergency_stop_bar')), findsOneWidget);
    expect(transport.calls, isEmpty);

    // Selecting Emergency Warning does not play automatically.
    final Finder emergencyCard =
        find.byKey(const Key('siren_card_emergencyWarning'));
    await tester.ensureVisible(emergencyCard);
    await tester.tap(emergencyCard);
    await tester.pumpAndSettle();
    expect(transport.calls, isEmpty);

    // Pressing PLAY triggers mandatory confirmation dialog.
    final Finder playButton = find.byKey(const Key('btn_play_siren'));
    await tester.ensureVisible(playButton);
    await tester.tap(playButton);
    await tester.pumpAndSettle();

    expect(find.text('Confirm Emergency Siren'), findsOneWidget);
    await tester.tap(find.byKey(const Key('btn_cancel_emergency')));
    await tester.pumpAndSettle();
    expect(find.text('SIREN STATUS: OFF'), findsOneWidget);
    expect(transport.calls, isEmpty);

    // Confirming emergency activates playback.
    await tester.ensureVisible(playButton);
    await tester.tap(playButton);
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('btn_confirm_emergency')));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 250));

    expect(find.text('SIREN STATUS: ON'), findsOneWidget);
    expect(transport.calls, <String>['play:emergencyWarning']);

    // Pressing prominent bottom STOP SIREN button stops playback immediately.
    await tester.tap(find.byKey(const Key('btn_emergency_stop_bar')));
    await tester.pumpAndSettle();

    expect(find.text('SIREN STATUS: OFF'), findsOneWidget);
    expect(transport.calls.last, 'stop');

    controller.dispose();
  });
}
