import 'package:flutter/material.dart';

import '../models/siren_type.dart';

/// Selectable maritime card for choosing one of the five lighthouse sirens.
/// Selecting a card highlights it as the current target without playing audio.
class SirenTypeCard extends StatelessWidget {
  const SirenTypeCard({
    super.key,
    required this.spec,
    required this.isSelected,
    required this.isPlayingThis,
    required this.isPausedThis,
    required this.onSelect,
  });

  final SirenSpec spec;
  final bool isSelected;
  final bool isPlayingThis;
  final bool isPausedThis;
  final VoidCallback onSelect;

  @override
  Widget build(BuildContext context) {
    final Color accent = spec.accentColor;
    final bool isActive = isPlayingThis || isPausedThis;

    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: onSelect,
        borderRadius: BorderRadius.circular(16),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 180),
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(16),
            gradient: LinearGradient(
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
              colors: isSelected
                  ? <Color>[
                      const Color(0xFF102A4A),
                      accent.withAlpha(36),
                    ]
                  : const <Color>[
                      Color(0xFF0A192F),
                      Color(0xFF0E223D),
                    ],
            ),
            border: Border.all(
              color: isSelected
                  ? accent
                  : isActive
                      ? accent.withAlpha(140)
                      : const Color(0xFF1E3A5F),
              width: isSelected ? 1.8 : 1.0,
            ),
            boxShadow: isSelected
                ? <BoxShadow>[
                    BoxShadow(
                      color: accent.withAlpha(42),
                      blurRadius: 14,
                      offset: const Offset(0, 6),
                    ),
                  ]
                : null,
          ),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: <Widget>[
              Container(
                width: 44,
                height: 44,
                decoration: BoxDecoration(
                  color: accent.withAlpha(isSelected ? 48 : 26),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: accent.withAlpha(110)),
                ),
                child: Icon(spec.icon, color: accent, size: 22),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: <Widget>[
                    Wrap(
                      spacing: 8,
                      runSpacing: 4,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      children: <Widget>[
                        Text(
                          spec.label,
                          style: const TextStyle(
                            color: Color(0xFFF8FAFC),
                            fontSize: 15,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 8,
                            vertical: 2,
                          ),
                          decoration: BoxDecoration(
                            color: accent.withAlpha(28),
                            borderRadius: BorderRadius.circular(6),
                          ),
                          child: Text(
                            spec.patternCode,
                            style: TextStyle(
                              color: accent,
                              fontSize: 10.5,
                              fontWeight: FontWeight.w700,
                              letterSpacing: 0.4,
                            ),
                          ),
                        ),
                        if (spec.requiresConfirmation)
                          Container(
                            padding: const EdgeInsets.symmetric(
                              horizontal: 7,
                              vertical: 2,
                            ),
                            decoration: BoxDecoration(
                              color: const Color(0x33EF4444),
                              borderRadius: BorderRadius.circular(6),
                              border: Border.all(
                                color: const Color(0x88EF4444),
                              ),
                            ),
                            child: const Text(
                              'CONFIRM REQUIRED',
                              style: TextStyle(
                                color: Color(0xFFFCA5A5),
                                fontSize: 10,
                                fontWeight: FontWeight.w800,
                              ),
                            ),
                          ),
                      ],
                    ),
                    const SizedBox(height: 5),
                    Text(
                      spec.description,
                      style: const TextStyle(
                        color: Color(0xFF94A3B8),
                        fontSize: 12.5,
                        height: 1.35,
                      ),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      'ESP32 Cmd: ${spec.esp32Command}',
                      style: const TextStyle(
                        color: Color(0xFF64748B),
                        fontSize: 11,
                        fontFamily: 'monospace',
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              Column(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: <Widget>[
                  Icon(
                    isSelected
                        ? Icons.radio_button_checked_rounded
                        : Icons.radio_button_unchecked_rounded,
                    color: isSelected ? accent : const Color(0xFF475569),
                    size: 20,
                  ),
                  if (isPlayingThis || isPausedThis) ...<Widget>[
                    const SizedBox(height: 8),
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 7,
                        vertical: 3,
                      ),
                      decoration: BoxDecoration(
                        color: accent.withAlpha(40),
                        borderRadius: BorderRadius.circular(999),
                      ),
                      child: Text(
                        isPlayingThis ? 'ON' : 'PAUSED',
                        style: TextStyle(
                          color: accent,
                          fontSize: 10,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                    ),
                  ],
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
