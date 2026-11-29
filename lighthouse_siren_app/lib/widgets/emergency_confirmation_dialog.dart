import 'package:flutter/material.dart';

import '../models/siren_type.dart';

/// Explicit safety confirmation dialog required before activating
/// emergency warning sounds.
class EmergencyConfirmationDialog extends StatelessWidget {
  const EmergencyConfirmationDialog({
    super.key,
    required this.siren,
    required this.stationName,
  });

  final SirenSpec siren;
  final String stationName;

  /// Displays the dialog and returns `true` only if the administrator confirms.
  static Future<bool> show(
    BuildContext context, {
    required SirenSpec siren,
    required String stationName,
  }) async {
    final bool? confirmed = await showDialog<bool>(
      context: context,
      barrierDismissible: false,
      builder: (BuildContext dialogContext) {
        return EmergencyConfirmationDialog(
          siren: siren,
          stationName: stationName,
        );
      },
    );
    return confirmed ?? false;
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      backgroundColor: const Color(0xFF0B1C34),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(18),
        side: const BorderSide(color: Color(0xFFEF4444), width: 1.5),
      ),
      title: const Row(
        children: <Widget>[
          Icon(
            Icons.warning_amber_rounded,
            color: Color(0xFFEF4444),
            size: 28,
          ),
          SizedBox(width: 10),
          Expanded(
            child: Text(
              'Confirm Emergency Siren',
              style: TextStyle(
                color: Color(0xFFF8FAFC),
                fontSize: 18,
                fontWeight: FontWeight.w800,
              ),
            ),
          ),
        ],
      ),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: const Color(0x26EF4444),
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: const Color(0x66EF4444)),
            ),
            child: Text(
              'You are about to activate "${siren.label}" at $stationName.',
              style: const TextStyle(
                color: Color(0xFFFECACA),
                fontSize: 13.5,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
          const SizedBox(height: 12),
          const Text(
            'Manual administrator confirmation is required before broadcasting high-urgency emergency alerts.',
            style: TextStyle(
              color: Color(0xFFCBD5E1),
              fontSize: 13,
              height: 1.4,
            ),
          ),
          const SizedBox(height: 10),
          const Text(
            'Reminder: This mobile application is an initial demonstration prototype, not a certified maritime safety system.',
            style: TextStyle(
              color: Color(0xFF94A3B8),
              fontSize: 12,
              fontStyle: FontStyle.italic,
            ),
          ),
        ],
      ),
      actions: <Widget>[
        TextButton(
          key: const Key('btn_cancel_emergency'),
          onPressed: () => Navigator.of(context).pop(false),
          child: const Text(
            'Cancel',
            style: TextStyle(
              color: Color(0xFFCBD5E1),
              fontWeight: FontWeight.w700,
            ),
          ),
        ),
        ElevatedButton.icon(
          key: const Key('btn_confirm_emergency'),
          onPressed: () => Navigator.of(context).pop(true),
          style: ElevatedButton.styleFrom(
            backgroundColor: const Color(0xFFDC2626),
            foregroundColor: Colors.white,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(10),
            ),
          ),
          icon: const Icon(Icons.campaign_rounded, size: 18),
          label: const Text(
            'ACTIVATE EMERGENCY',
            style: TextStyle(fontWeight: FontWeight.w800),
          ),
        ),
      ],
    );
  }
}
