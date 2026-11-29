# Lighthouse Siren Control System (Flutter Mobile Demonstration)

Mobile demonstration application built with **Flutter & Dart** allowing an authorized administrator to manually select, play, pause, repeat, adjust volume, and stop lighthouse warning sirens using local sample `.wav` audio via `audioplayers`.

> **Safety Notice**: This initial version is a mobile demonstration prototype using local audio playback — **not** a certified maritime safety system. Sirens **never** activate automatically.

---

## Key Features & Safety Rules Enforced
1. **Authorized Administrator Login Only**: Username and password required before dashboard access or siren activation (`lib/services/auth_service.dart`).
2. **Never Auto-Plays**: Launching the app, logging in, or tapping a siren option never starts sound playback automatically.
3. **Five Manual Siren Signals** (`assets/audio/`):
   - **Long Blast** (`audio/long_blast.wav`)
   - **Short Blast** (`audio/short_blast.wav`)
   - **Double Blast** (`audio/double_blast.wav`)
   - **Triple Blast** (`audio/triple_blast.wav`)
   - **Emergency Warning** (`audio/emergency_warning.wav`)
4. **Manual Emergency Confirmation**: Activating **Emergency Warning** always requires explicit confirmation in `EmergencyConfirmationDialog`.
5. **Accessible Controls & Persistent STOP**: `PLAY`/`RESUME`, `PAUSE`, `STOP`, `VOLUME` slider, `REPEAT` toggle, plus a pinned `STOP SIREN` bar at the bottom of the dashboard.
6. **ESP32 & IoT Ready Architecture**: `SirenTransport` (`lib/services/siren_transport.dart`) decouples UI/controller logic from playback so `LocalAudioSirenTransport` can later be swapped or paired with `Esp32IoTSirenTransport` (HTTP/MQTT/WebSocket relay control).

---

## Demo Administrator Credentials
- **Username**: `admin` / **Password**: `Lighthouse@2026`
- **Username**: `keeper` / **Password**: `Coast@2026`

---

## Setup & Running (Flutter SDK Required)
1. Ensure Flutter SDK (`>=3.4.0`) and Android toolchain are installed.
2. From `lighthouse_siren_app/`, fetch dependencies and generate Gradle wrapper / platform runner files if building for the first time:
   ```bash
   flutter pub get
   flutter create . --platforms=android
   ```
3. Run unit and widget tests:
   ```bash
   flutter test
   ```
4. Run on an Android device or emulator:
   ```bash
   flutter run
   ```

---

## Future ESP32 IoT Hardware Integration
Implement HTTP or MQTT transport inside `Esp32IoTSirenTransport` in `lib/services/siren_transport.dart` using `buildCommandPayload(...)` and pass it into `SirenController` in `lib/main.dart`.
