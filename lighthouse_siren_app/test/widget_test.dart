import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lighthouse_siren_control/controllers/lighthouse_controller.dart';
import 'package:lighthouse_siren_control/main.dart';

void main() {
  testWidgets(
      'Digital Lighthouse UI displays station ID and initial NORMAL status',
      (tester) async {
    final controller = LighthouseController(
      initialServerUrl: 'ws://127.0.0.1:9999/ws/lighthouse',
      autoConnect: false,
    );

    await tester.pumpWidget(
      DigitalLighthouseApp(controller: controller),
    );

    // Verify Station ID badge
    expect(find.text('LIGHTHOUSE_001'), findsOneWidget);

    // Verify initial NORMAL condition
    expect(find.text('STATUS: NORMAL'), findsOneWidget);
    expect(find.textContaining('Beacon: OFF'), findsOneWidget);

    // Verify ZERO clickable buttons exist anywhere on the screen (it is a physical lighthouse display)
    // Verify Volume Slider exists on screen
    expect(find.byType(Slider), findsOneWidget);
    expect(find.text('VOLUME'), findsOneWidget);

    // Verify ZERO administrative/clickable buttons exist anywhere on the screen
    expect(find.byType(ElevatedButton), findsNothing);
    expect(find.byType(IconButton), findsNothing);
    expect(find.byType(TextButton), findsNothing);

    controller.dispose();
  });
}
