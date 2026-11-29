import 'package:flutter/material.dart';

import '../models/siren_state.dart';

/// Sound control panel providing manual PLAY, PAUSE, STOP, VOLUME, and REPEAT.
class PlaybackControlPanel extends StatelessWidget {
  const PlaybackControlPanel({
    super.key,
    required this.snapshot,
    required this.onPlay,
    required this.onPause,
    required this.onStop,
    required this.onVolumeChanged,
    required this.onRepeatChanged,
  });

  final SirenSystemSnapshot snapshot;
  final VoidCallback onPlay;
  final VoidCallback onPause;
  final VoidCallback onStop;
  final ValueChanged<double> onVolumeChanged;
  final ValueChanged<bool> onRepeatChanged;

  @override
  Widget build(BuildContext context) {
    final Color accent = snapshot.selectedSiren.accentColor;
    final bool isPlaying = snapshot.isSirenOn;
    final bool isPaused = snapshot.isSirenPaused;
    final int volumePercent = (snapshot.volume * 100).round();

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
              Icon(Icons.graphic_eq_rounded, color: accent, size: 20),
              const SizedBox(width: 8),
              const Expanded(
                child: Text(
                  'SOUND CONTROL PANEL',
                  style: TextStyle(
                    color: Color(0xFFE2E8F0),
                    fontSize: 13,
                    fontWeight: FontWeight.w800,
                    letterSpacing: 0.9,
                  ),
                ),
              ),
              Text(
                snapshot.statusLabel,
                style: TextStyle(
                  color: isPlaying
                      ? accent
                      : isPaused
                          ? const Color(0xFFF59E0B)
                          : const Color(0xFF94A3B8),
                  fontSize: 12,
                  fontWeight: FontWeight.w800,
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: const Color(0xFF061325),
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: accent.withAlpha(90)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: <Widget>[
                const Text(
                  'CURRENT SELECTED SIREN',
                  style: TextStyle(
                    color: Color(0xFF64748B),
                    fontSize: 10.5,
                    fontWeight: FontWeight.w700,
                    letterSpacing: 0.8,
                  ),
                ),
                const SizedBox(height: 4),
                Row(
                  children: <Widget>[
                    Icon(snapshot.selectedSiren.icon, color: accent, size: 20),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        snapshot.selectedSiren.label,
                        style: const TextStyle(
                          color: Color(0xFFF8FAFC),
                          fontSize: 15.5,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ),
                    Text(
                      snapshot.selectedSiren.patternCode,
                      style: TextStyle(
                        color: accent,
                        fontSize: 11.5,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 14),
          LayoutBuilder(
            builder: (BuildContext context, BoxConstraints constraints) {
              return Row(
                children: <Widget>[
                  Expanded(
                    child: ElevatedButton.icon(
                      key: const Key('btn_play_siren'),
                      onPressed: isPlaying ? null : onPlay,
                      style: ElevatedButton.styleFrom(
                        backgroundColor: accent,
                        disabledBackgroundColor: accent.withAlpha(65),
                        foregroundColor: const Color(0xFF041122),
                        disabledForegroundColor: const Color(0xFF94A3B8),
                        padding: const EdgeInsets.symmetric(
                          vertical: 14,
                          horizontal: 6,
                        ),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12),
                        ),
                      ),
                      icon: const Icon(Icons.play_arrow_rounded, size: 20),
                      label: FittedBox(
                        fit: BoxFit.scaleDown,
                        child: Text(
                          isPaused ? 'RESUME' : 'PLAY',
                          style: const TextStyle(
                            fontWeight: FontWeight.w800,
                            letterSpacing: 0.6,
                          ),
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: OutlinedButton.icon(
                      key: const Key('btn_pause_siren'),
                      onPressed: isPlaying ? onPause : null,
                      style: OutlinedButton.styleFrom(
                        foregroundColor: const Color(0xFFFBBF24),
                        disabledForegroundColor: const Color(0xFF475569),
                        side: BorderSide(
                          color: isPlaying
                              ? const Color(0xFFF59E0B)
                              : const Color(0xFF1E3A5F),
                        ),
                        padding: const EdgeInsets.symmetric(
                          vertical: 14,
                          horizontal: 6,
                        ),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12),
                        ),
                      ),
                      icon: const Icon(Icons.pause_rounded, size: 20),
                      label: const FittedBox(
                        fit: BoxFit.scaleDown,
                        child: Text(
                          'PAUSE',
                          style: TextStyle(
                            fontWeight: FontWeight.w800,
                            letterSpacing: 0.6,
                          ),
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: ElevatedButton.icon(
                      key: const Key('btn_stop_siren_panel'),
                      onPressed: snapshot.isSirenOff ? null : onStop,
                      style: ElevatedButton.styleFrom(
                        backgroundColor: const Color(0xFFDC2626),
                        disabledBackgroundColor: const Color(0xFF1E293B),
                        foregroundColor: Colors.white,
                        disabledForegroundColor: const Color(0xFF64748B),
                        padding: const EdgeInsets.symmetric(
                          vertical: 14,
                          horizontal: 6,
                        ),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(12),
                        ),
                      ),
                      icon: const Icon(Icons.stop_rounded, size: 20),
                      label: const FittedBox(
                        fit: BoxFit.scaleDown,
                        child: Text(
                          'STOP',
                          style: TextStyle(
                            fontWeight: FontWeight.w800,
                            letterSpacing: 0.6,
                          ),
                        ),
                      ),
                    ),
                  ),
                ],
              );
            },
          ),
          const SizedBox(height: 16),
          Row(
            children: <Widget>[
              const Icon(
                Icons.volume_up_rounded,
                color: Color(0xFF38BDF8),
                size: 20,
              ),
              const SizedBox(width: 8),
              const Text(
                'VOLUME',
                style: TextStyle(
                  color: Color(0xFFCBD5E1),
                  fontSize: 12.5,
                  fontWeight: FontWeight.w700,
                  letterSpacing: 0.6,
                ),
              ),
              const Spacer(),
              Text(
                '$volumePercent%',
                style: const TextStyle(
                  color: Color(0xFF38BDF8),
                  fontSize: 13,
                  fontWeight: FontWeight.w800,
                ),
              ),
            ],
          ),
          SliderTheme(
            data: SliderTheme.of(context).copyWith(
              activeTrackColor: const Color(0xFF38BDF8),
              inactiveTrackColor: const Color(0xFF1E3A5F),
              thumbColor: const Color(0xFF7DD3FC),
              overlayColor: const Color(0x3338BDF8),
            ),
            child: Slider(
              key: const Key('slider_siren_volume'),
              value: snapshot.volume,
              min: 0.0,
              max: 1.0,
              divisions: 20,
              label: '$volumePercent%',
              onChanged: onVolumeChanged,
            ),
          ),
          const Divider(color: Color(0xFF172E4D), height: 20),
          Row(
            children: <Widget>[
              const Icon(
                Icons.repeat_rounded,
                color: Color(0xFF38BDF8),
                size: 20,
              ),
              const SizedBox(width: 10),
              const Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: <Widget>[
                    Text(
                      'REPEAT SIREN',
                      style: TextStyle(
                        color: Color(0xFFE2E8F0),
                        fontSize: 13,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    SizedBox(height: 2),
                    Text(
                      'Loop playback continuously until STOP or PAUSE',
                      style: TextStyle(
                        color: Color(0xFF94A3B8),
                        fontSize: 11.5,
                      ),
                    ),
                  ],
                ),
              ),
              Switch(
                key: const Key('switch_repeat_siren'),
                value: snapshot.repeatEnabled,
                activeTrackColor: const Color(0xFF0284C7),
                inactiveTrackColor: const Color(0xFF1E3A5F),
                thumbColor: const WidgetStatePropertyAll<Color>(Colors.white),
                onChanged: onRepeatChanged,
              ),
            ],
          ),
        ],
      ),
    );
  }
}
