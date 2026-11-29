import 'package:flutter/material.dart';

import '../controllers/siren_controller.dart';
import '../models/siren_state.dart';
import '../models/siren_type.dart';
import '../widgets/emergency_confirmation_dialog.dart';
import '../widgets/lighthouse_beacon_header.dart';
import '../widgets/playback_control_panel.dart';
import '../widgets/siren_type_card.dart';

/// Main administrator dashboard for manually selecting, activating,
/// pausing, repeating, and stopping lighthouse sirens.
class AdminDashboardScreen extends StatelessWidget {
  const AdminDashboardScreen({
    super.key,
    required this.controller,
  });

  final SirenController controller;

  Future<void> _handlePlayPressed(BuildContext context) async {
    final SirenSystemSnapshot snapshot = controller.snapshot;
    if (controller.requiresManualConfirmationBeforePlay) {
      final bool confirmed = await EmergencyConfirmationDialog.show(
        context,
        siren: snapshot.selectedSiren,
        stationName: snapshot.stationName,
      );
      if (!confirmed) {
        return;
      }
      await controller.activateSelectedSiren(confirmedEmergency: true);
      return;
    }

    await controller.activateSelectedSiren();
  }

  Future<void> _showEsp32EndpointDialog(BuildContext context) async {
    final String? updated = await showDialog<String>(
      context: context,
      builder: (BuildContext dialogContext) {
        return _Esp32EndpointDialog(
          initialEndpoint: controller.snapshot.esp32Endpoint,
        );
      },
    );
    if (updated != null && updated.trim().isNotEmpty) {
      await controller.updateEsp32Endpoint(updated);
    }
  }

  @override
  Widget build(BuildContext context) {
    final SirenSystemSnapshot snapshot = controller.snapshot;
    final String adminName =
        controller.currentAdmin?.displayName ?? 'Authorized Admin';

    return Scaffold(
      backgroundColor: const Color(0xFF040D1A),
      body: Container(
        decoration: const BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: <Color>[
              Color(0xFF040D1A),
              Color(0xFF07162B),
              Color(0xFF050F1E),
            ],
          ),
        ),
        child: SafeArea(
          child: LayoutBuilder(
            builder: (BuildContext context, BoxConstraints constraints) {
              final bool wideScreen = constraints.maxWidth >= 760;

              return SingleChildScrollView(
                padding: const EdgeInsets.fromLTRB(16, 14, 16, 24),
                child: Center(
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 1020),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: <Widget>[
                        LighthouseBeaconHeader(
                          snapshot: snapshot,
                          adminDisplayName: adminName,
                          onLogout: controller.logout,
                        ),
                        const SizedBox(height: 12),
                        _DemoSafetyNotice(lastError: snapshot.lastError, onDismissError: controller.clearError),
                        const SizedBox(height: 14),
                        if (wideScreen)
                          Row(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: <Widget>[
                              Expanded(
                                flex: 6,
                                child: _SirenCatalogSection(
                                  snapshot: snapshot,
                                  onSelect: controller.selectSiren,
                                ),
                              ),
                              const SizedBox(width: 16),
                              Expanded(
                                flex: 5,
                                child: Column(
                                  children: <Widget>[
                                    PlaybackControlPanel(
                                      snapshot: snapshot,
                                      onPlay: () => _handlePlayPressed(context),
                                      onPause: controller.pauseSiren,
                                      onStop: () => controller.stopSiren(),
                                      onVolumeChanged: controller.setVolume,
                                      onRepeatChanged: controller.setRepeat,
                                    ),
                                    const SizedBox(height: 14),
                                    _IoTReadinessCard(
                                      snapshot: snapshot,
                                      onEditEndpoint: () =>
                                          _showEsp32EndpointDialog(context),
                                    ),
                                    const SizedBox(height: 14),
                                    _AuditLogCard(entries: snapshot.auditLog),
                                  ],
                                ),
                              ),
                            ],
                          )
                        else ...<Widget>[
                          PlaybackControlPanel(
                            snapshot: snapshot,
                            onPlay: () => _handlePlayPressed(context),
                            onPause: controller.pauseSiren,
                            onStop: () => controller.stopSiren(),
                            onVolumeChanged: controller.setVolume,
                            onRepeatChanged: controller.setRepeat,
                          ),
                          const SizedBox(height: 16),
                          _SirenCatalogSection(
                            snapshot: snapshot,
                            onSelect: controller.selectSiren,
                          ),
                          const SizedBox(height: 16),
                          _IoTReadinessCard(
                            snapshot: snapshot,
                            onEditEndpoint: () =>
                                _showEsp32EndpointDialog(context),
                          ),
                          const SizedBox(height: 14),
                          _AuditLogCard(entries: snapshot.auditLog),
                        ],
                      ],
                    ),
                  ),
                ),
              );
            },
          ),
        ),
      ),
      bottomNavigationBar: SafeArea(
        top: false,
        child: Container(
          padding: const EdgeInsets.fromLTRB(16, 10, 16, 12),
          decoration: const BoxDecoration(
            color: Color(0xFF061325),
            border: Border(
              top: BorderSide(color: Color(0xFF1E3A5F)),
            ),
          ),
          child: Center(
            heightFactor: 1.0,
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 1020),
              child: Row(
              children: <Widget>[
                Expanded(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: <Widget>[
                      Text(
                        snapshot.isSirenOn
                            ? 'ACTIVE: ${snapshot.activeSiren?.label ?? snapshot.selectedSiren.label}'
                            : snapshot.isSirenPaused
                                ? 'PAUSED: ${snapshot.activeSiren?.label ?? snapshot.selectedSiren.label}'
                                : 'READY: ${snapshot.selectedSiren.label}',
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(
                          color: Color(0xFFE2E8F0),
                          fontSize: 12.5,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      Text(
                        'Vol ${(snapshot.volume * 100).round()}% • Repeat ${snapshot.repeatEnabled ? 'ON' : 'OFF'}',
                        style: const TextStyle(
                          color: Color(0xFF94A3B8),
                          fontSize: 11,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 12),
                ElevatedButton.icon(
                  key: const Key('btn_emergency_stop_bar'),
                  onPressed: () => controller.stopSiren(
                    reason: 'Manual STOP bar pressed by administrator',
                  ),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFFDC2626),
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(
                      horizontal: 18,
                      vertical: 14,
                    ),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12),
                    ),
                  ),
                  icon: const Icon(Icons.stop_circle_rounded, size: 22),
                  label: const Text(
                    'STOP SIREN',
                    style: TextStyle(
                      fontWeight: FontWeight.w900,
                      letterSpacing: 0.7,
                    ),
                  ),
                ),
              ],
            ),
            ),
          ),
        ),
      ),
    );
  }
}

class _DemoSafetyNotice extends StatelessWidget {
  const _DemoSafetyNotice({
    required this.lastError,
    required this.onDismissError,
  });

  final String? lastError;
  final VoidCallback onDismissError;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: <Widget>[
        Container(
          width: double.infinity,
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
          decoration: BoxDecoration(
            color: const Color(0x1A38BDF8),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: const Color(0x5538BDF8)),
          ),
          child: const Row(
            children: <Widget>[
              Icon(
                Icons.info_outline_rounded,
                color: Color(0xFF7DD3FC),
                size: 18,
              ),
              SizedBox(width: 10),
              Expanded(
                child: Text(
                  'Mobile Demonstration Version — Sirens never trigger automatically. Not a certified real-world maritime safety system.',
                  style: TextStyle(
                    color: Color(0xFFBAE6FD),
                    fontSize: 12,
                    fontWeight: FontWeight.w500,
                  ),
                ),
              ),
            ],
          ),
        ),
        if (lastError != null) ...<Widget>[
          const SizedBox(height: 10),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
            decoration: BoxDecoration(
              color: const Color(0x26EF4444),
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: const Color(0x88EF4444)),
            ),
            child: Row(
              children: <Widget>[
                const Icon(
                  Icons.warning_rounded,
                  color: Color(0xFFFCA5A5),
                  size: 18,
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    lastError!,
                    style: const TextStyle(
                      color: Color(0xFFFECACA),
                      fontSize: 12,
                    ),
                  ),
                ),
                IconButton(
                  onPressed: onDismissError,
                  icon: const Icon(
                    Icons.close_rounded,
                    color: Color(0xFFFCA5A5),
                    size: 18,
                  ),
                  visualDensity: VisualDensity.compact,
                ),
              ],
            ),
          ),
        ],
      ],
    );
  }
}

class _SirenCatalogSection extends StatelessWidget {
  const _SirenCatalogSection({
    required this.snapshot,
    required this.onSelect,
  });

  final SirenSystemSnapshot snapshot;
  final ValueChanged<SirenSpec> onSelect;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFF0A192F),
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: const Color(0xFF1E3A5F)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          const Row(
            children: <Widget>[
              Icon(Icons.campaign_rounded, color: Color(0xFF38BDF8), size: 20),
              SizedBox(width: 8),
              Text(
                'AVAILABLE SIREN TYPES',
                style: TextStyle(
                  color: Color(0xFFE2E8F0),
                  fontSize: 13,
                  fontWeight: FontWeight.w800,
                  letterSpacing: 0.9,
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          const Text(
            'Select a signal pattern below, then press PLAY manually.',
            style: TextStyle(color: Color(0xFF94A3B8), fontSize: 12),
          ),
          const SizedBox(height: 12),
          for (int i = 0; i < SirenSpec.catalog.length; i++) ...<Widget>[
            SirenTypeCard(
              key: Key('siren_card_${SirenSpec.catalog[i].type.name}'),
              spec: SirenSpec.catalog[i],
              isSelected:
                  snapshot.selectedSiren.type == SirenSpec.catalog[i].type,
              isPlayingThis: snapshot.isSirenOn &&
                  snapshot.activeSiren?.type == SirenSpec.catalog[i].type,
              isPausedThis: snapshot.isSirenPaused &&
                  snapshot.activeSiren?.type == SirenSpec.catalog[i].type,
              onSelect: () => onSelect(SirenSpec.catalog[i]),
            ),
            if (i != SirenSpec.catalog.length - 1) const SizedBox(height: 10),
          ],
        ],
      ),
    );
  }
}

class _IoTReadinessCard extends StatelessWidget {
  const _IoTReadinessCard({
    required this.snapshot,
    required this.onEditEndpoint,
  });

  final SirenSystemSnapshot snapshot;
  final VoidCallback onEditEndpoint;

  @override
  Widget build(BuildContext context) {
    final SirenSpec spec = snapshot.selectedSiren;
    final String action = snapshot.isSirenOn
        ? 'PLAY'
        : snapshot.isSirenPaused
            ? 'PAUSE'
            : 'STOP';

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFF0A192F),
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: const Color(0xFF1E3A5F)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Row(
            children: <Widget>[
              const Icon(
                Icons.memory_rounded,
                color: Color(0xFF38BDF8),
                size: 20,
              ),
              const SizedBox(width: 8),
              const Expanded(
                child: Text(
                  'ESP32 & IOT INTEGRATION ARCHITECTURE',
                  style: TextStyle(
                    color: Color(0xFFE2E8F0),
                    fontSize: 12.5,
                    fontWeight: FontWeight.w800,
                    letterSpacing: 0.8,
                  ),
                ),
              ),
              TextButton(
                onPressed: onEditEndpoint,
                child: const Text(
                  'Configure',
                  style: TextStyle(
                    color: Color(0xFF38BDF8),
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            'Active Transport: Local Sample Audio (SirenTransport abstraction ready for Esp32IoTSirenTransport)',
            style: const TextStyle(color: Color(0xFF94A3B8), fontSize: 12),
          ),
          const SizedBox(height: 10),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: const Color(0xFF061325),
              borderRadius: BorderRadius.circular(10),
              border: Border.all(color: const Color(0xFF173052)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: <Widget>[
                Text(
                  'Target Node: ${snapshot.esp32Endpoint}',
                  style: const TextStyle(
                    color: Color(0xFF7DD3FC),
                    fontSize: 11.5,
                    fontFamily: 'monospace',
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  'Payload: {"action": "$action", "command": "${spec.esp32Command}", "volume": ${(snapshot.volume * 100).round()}, "repeat": ${snapshot.repeatEnabled}}',
                  style: const TextStyle(
                    color: Color(0xFFCBD5E1),
                    fontSize: 11,
                    fontFamily: 'monospace',
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _AuditLogCard extends StatelessWidget {
  const _AuditLogCard({required this.entries});

  final List<SirenAuditEntry> entries;

  @override
  Widget build(BuildContext context) {
    final List<SirenAuditEntry> visibleEntries = entries.take(6).toList();

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFF0A192F),
        borderRadius: BorderRadius.circular(18),
        border: Border.all(color: const Color(0xFF1E3A5F)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          const Row(
            children: <Widget>[
              Icon(
                Icons.history_rounded,
                color: Color(0xFF38BDF8),
                size: 20,
              ),
              SizedBox(width: 8),
              Text(
                'MANUAL OPERATOR LOG',
                style: TextStyle(
                  color: Color(0xFFE2E8F0),
                  fontSize: 12.5,
                  fontWeight: FontWeight.w800,
                  letterSpacing: 0.8,
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          if (visibleEntries.isEmpty)
            const Text(
              'No operator events recorded yet.',
              style: TextStyle(color: Color(0xFF64748B), fontSize: 12),
            )
          else
            for (final SirenAuditEntry entry in visibleEntries)
              Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: <Widget>[
                    Text(
                      entry.formattedTime,
                      style: const TextStyle(
                        color: Color(0xFF64748B),
                        fontSize: 11,
                        fontFamily: 'monospace',
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        '${entry.actor}: ${entry.message}',
                        style: TextStyle(
                          color: entry.isEmergency
                              ? const Color(0xFFFCA5A5)
                              : const Color(0xFFCBD5E1),
                          fontSize: 12,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
        ],
      ),
    );
  }
}

class _Esp32EndpointDialog extends StatefulWidget {
  const _Esp32EndpointDialog({required this.initialEndpoint});

  final String initialEndpoint;

  @override
  State<_Esp32EndpointDialog> createState() => _Esp32EndpointDialogState();
}

class _Esp32EndpointDialogState extends State<_Esp32EndpointDialog> {
  late final TextEditingController _textController;

  @override
  void initState() {
    super.initState();
    _textController = TextEditingController(text: widget.initialEndpoint);
  }

  @override
  void dispose() {
    _textController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      backgroundColor: const Color(0xFF0B1C34),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: const BorderSide(color: Color(0xFF1E3A5F)),
      ),
      title: const Text(
        'ESP32 IoT Controller Endpoint',
        style: TextStyle(
          color: Color(0xFFF8FAFC),
          fontSize: 17,
          fontWeight: FontWeight.w700,
        ),
      ),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          const Text(
            'Configure the target REST / WebSocket endpoint used when switching from local mobile demo audio to live ESP32 lighthouse relay hardware.',
            style: TextStyle(color: Color(0xFF94A3B8), fontSize: 12.5),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _textController,
            style: const TextStyle(color: Color(0xFFF8FAFC)),
            decoration: InputDecoration(
              hintText: 'http://192.168.4.1/api/siren',
              hintStyle: const TextStyle(color: Color(0xFF475569)),
              filled: true,
              fillColor: const Color(0xFF061325),
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(10),
              ),
            ),
          ),
        ],
      ),
      actions: <Widget>[
        TextButton(
          onPressed: () => Navigator.of(context).pop(),
          child: const Text(
            'Cancel',
            style: TextStyle(color: Color(0xFFCBD5E1)),
          ),
        ),
        ElevatedButton(
          onPressed: () => Navigator.of(context).pop(_textController.text),
          style: ElevatedButton.styleFrom(
            backgroundColor: const Color(0xFF0EA5E9),
            foregroundColor: const Color(0xFF041122),
          ),
          child: const Text(
            'Save',
            style: TextStyle(fontWeight: FontWeight.w800),
          ),
        ),
      ],
    );
  }
}
