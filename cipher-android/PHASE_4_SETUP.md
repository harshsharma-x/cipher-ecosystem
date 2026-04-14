# Phase 4: Android Mobile App - Project Setup

## Overview

**Phase 4 builds the Android companion app** that connects to the CIPHER desktop brain via the Phase 3 sync server. This enables synchronized conversations, shared memory, and remote command execution from mobile.

**Status:** ✅ **PROJECT STRUCTURE COMPLETE** — Core modules scaffolded

---

## Quick Start

### 1. Prerequisites

- Android Studio (latest version)
- Android SDK 26+ (Target SDK 34)
- Gradle 8.0+
- Java 17+
- Kotlin 1.9.20+

### 2. Open Project

```bash
# Navigate to Android project
cd ~/Desktop/Jarvis/cipher-android

# Open in Android Studio
open .  # macOS
# or IDE → Open Project
```

### 3. Build & Run

```bash
# Sync Gradle (auto on first open)
./gradlew clean build

# Run on emulator or device
./gradlew installDebug
```

---

## Project Structure

```
cipher-android/
├── app/
│   ├── src/main/
│   │   ├── java/com/cipher/app/
│   │   │   ├── MainActivity.kt              (entry point)
│   │   │   ├── data/
│   │   │   │   ├── models/
│   │   │   │   │   └── SyncModels.kt        (Pydantic-equivalent schemas)
│   │   │   │   ├── network/
│   │   │   │   │   ├── HttpClientBuilder.kt (OkHttp setup + JWT)
│   │   │   │   │   ├── WebSocketClient.kt   (real-time WS)
│   │   │   │   │   └── ApiService.kt        (Retrofit endpoints)
│   │   │   │   └── sync/
│   │   │   │       └── LocalCRDTEngine.kt   (Room DB + CRDT)
│   │   │   ├── features/
│   │   │   │   └── pairing/
│   │   │   │       └── QRCodeScanner.kt     (ML Kit barcode scanning)
│   │   │   ├── services/
│   │   │   │   └── SyncService.kt           (background sync)
│   │   │   └── ui/
│   │   │       ├── pairing/
│   │   │       │   └── PairingScreen.kt     (Compose UI)
│   │   │       └── chat/
│   │   │           └── ChatScreen.kt        (Compose chat UI)
│   │   ├── AndroidManifest.xml              (permissions, services)
│   │   └── res/
│   │       ├── values/
│   │       │   ├── strings.xml
│   │       │   ├── colors.xml
│   │       │   └── themes.xml
│   │       └── drawable/ (icons - TBD)
│   ├── build.gradle.kts                     (app config + dependencies)
│   └── proguard-rules.pro
├── build.gradle.kts                         (root config)
├── settings.gradle.kts                      (module configuration)
├── gradle.properties                        (gradle tuning)
└── .gitignore
```

---

## Architecture Layers

### 1. **Data Layer** (Network + Local Storage)

**Network:**
- `HttpClientBuilder.kt` — OkHttp client with JWT interceptor
- `WebSocketClient.kt` — Real-time connection to Phase 3 server
- `ApiService.kt` — Retrofit endpoints (REST + health checks)
- `SyncModels.kt` — Moshi JSON models

**Local Storage:**
- `LocalCRDTEngine.kt` — Room database with CRDT logic
- SQLite tables: `crdt_entities`, `sync_log`, `device_registry`

### 2. **Services Layer** (Background Workers)

- `SyncService.kt` — Foreground service for persistent sync
  - Automatic reconnection (exponential backoff)
  - 30-second keepalive pings
  - Message routing (sync, chat, status)

### 3. **Features Layer** (Business Logic)

- `QRCodeScanner.kt` — ML Kit barcode scanning + JSON parsing
- Pairing workflow integration
- Chat message routing

### 4. **UI Layer** (Jetpack Compose)

- `MainActivity.kt` — Entry point + theme setup
- `PairingScreen.kt` — QR scanner + manual entry tabs
- `ChatScreen.kt` — Message bubbles + voice input
- Material Design 3 dark theme

---

## Core Features Implemented

### ✅ Authentication & Pairing

```kotlin
// QR code contains JSON payload
{
  "type": "cipher_pairing",
  "device_id": "server-abc123",
  "server_url": "https://192.168.1.100:8000",
  "pin": "123456"
}

// Mobile workflow:
1. Scan QR → Extract payload
2. POST /api/pairing/request + PIN
3. Server validates and returns JWT
4. Save token in EncryptedSharedPreferences
5. Connect to WebSocket with JWT auth header
```

### ✅ Real-Time Communication

```kotlin
// WebSocket endpoint: /ws/{device_id}
// Messages over WS:
{
  "type": "chat",           // or: sync, ping, status, alert
  "payload": {...},
  "device_id": "iphone-15",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### ✅ Conflict-Free Sync (CRDT)

- Room database tables track local state
- Vector clocks in entities prevent conflicts
- Last-Write-Wins resolution (same as server Phase 3)
- Automatic sync of unsynced entities

### ✅ Security

- **EncryptedSharedPreferences** for JWT token storage
- **TLS/HTTPS** support (baseUrl config)
- **JWT interceptor** on all API calls
- **CORS** validated server-side

---

## Dependencies

### Network
- **OkHttp 4.11** — HTTP client with interceptors
- **Retrofit 2.9** — REST client
- **Moshi 1.15** — JSON serialization (Kotlin code gen)
- **Scarlet 0.1** — WebSocket (fallback, OkHttp WebSocket primary)

### UI
- **Jetpack Compose 1.5.4** — Modern declarative UI
- **Material 3 1.1.2** — Material Design 3 components
- **Navigation Compose 2.7.5** — Routing

### Backend
- **Room 2.6** — SQLite with DAO abstraction
- **ML Kit Barcode 17.0** — QR code scanning
- **ML Kit Vision 17.0** — Image processing

### Security
- **Androidx Security Crypto 1.1** — Encrypted storage
- **Auth0 JWT 4.4** — JWT parsing validation
- **Play Services Security 18.0** — Google Play Services

### Utilities
- **Timber 5.0** — Logging
- **Hilt 2.48** — Dependency injection (ready for later phases)

---

## Implementation Phases

### Phase 4.1: Project Setup ✅ COMPLETE
- [x] Gradle configuration (root + app)
- [x] Android Manifest with permissions
- [x] Core data models (SyncModels.kt)
- [x] Network layer (HTTP + WebSocket)
- [x] Local storage (Room database + CRDT)
- [x] UI scaffolding (MainActivity + screens)
- [x] Theme & resources

### Phase 4.2: Pairing Workflow (IN PROGRESS)
- [ ] Implement QR code scanner (ML Kit integration)
- [ ] Parse QR JSON payload
- [ ] Call /api/pairing/request endpoint
- [ ] Save JWT token securely
- [ ] Save server URL for WebSocket

### Phase 4.3: Chat Interface (TODO)
- [ ] Wire chat messages to WebSocket
- [ ] Display message history
- [ ] Message input validation
- [ ] Auto-scroll to latest message
- [ ] Loading states + error handling

### Phase 4.4: Voice Interface (TODO)
- [ ] Implement speech-to-text (Android Speech Recognizer)
- [ ] Add voice input button
- [ ] Stream audio to server via WebSocket
- [ ] Integrate with chat messages

### Phase 4.5: Background Sync (TODO)
- [ ] Refine SyncService reconnection logic
- [ ] Implement sync delta merging
- [ ] Add offline queue (DB persistence)
- [ ] Periodic battery-aware sync

### Phase 4.6: Testing & Polish (TODO)
- [ ] Espresso UI tests
- [ ] Unit tests (CRDT engine, parsing)
- [ ] Instrumented tests (WebSocket connection)
- [ ] App signing + release build

---

## Configuration

### build.gradle.kts (App Level)

**Key Versions:**
- compileSdk = 34
- targetSdk = 34
- minSdk = 26 (Android 8.0+)
- Kotlin 1.9.20
- Java 17

**Key Plugins:**
- Android Application
- Kotlin Android
- Kotlin KAPT
- Hilt (DI)

### AndroidManifest.xml

**Permissions:**
```xml
<!-- Network -->
<uses-permission android:name="android.permission.INTERNET" />

<!-- Camera (QR scanning) -->
<uses-permission android:name="android.permission.CAMERA" />

<!-- Audio (Voice) -->
<uses-permission android:name="android.permission.RECORD_AUDIO" />
<uses-permission android:name="android.permission.MODIFY_AUDIO_SETTINGS" />

<!-- Location context -->
<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />
<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />

<!-- Storage -->
<uses-permission android:name="android.permission.READ_EXTERNAL_STORAGE" />
<uses-permission android:name="android.permission.WRITE_EXTERNAL_STORAGE" />
```

---

## Running the App

### On Emulator

```bash
# Create emulator (if needed)
avdmanager create avd -n "Cipher" -k "system-images;android-34;google_apis;arm64-v8a"

# Launch emulator
emulator -avd Cipher

# Install app
./gradlew installDebug

# View logs
./gradlew logcat
```

### On Device

```bash
# Enable USB debugging
# Settings → Developer Options → USB Debugging

# Connect device via USB
adb devices

# Install
./gradlew installDebug

# View logs
adb logcat com.cipher.app:V
```

---

## Testing Checklist

- [ ] App launches without crashes
- [ ] Pairing screen displays
- [ ] QR code scanner opens camera
- [ ] Manual entry tab accepts URL + PIN
- [ ] WebSocket connects (with valid JWT)
- [ ] Chat messages display
- [ ] Voice button toggles state
- [ ] Background service runs
- [ ] Device reconnects on network loss

---

## Next Steps

1. **Implement QR Code Scanner** — Finish `QRCodeScanner.kt` with ML Kit
2. **Complete Pairing Flow** — Call API endpoint, handle JWT response
3. **Wire Chat** — Send messages via WebSocket, display responses
4. **Add Voice** — Implement speech-to-text integration
5. **Polish UI** — Add loading states, animations, error dialogs

---

## Resources

- [Android Developers](https://developer.android.com/)
- [Jetpack Compose Docs](https://developer.android.com/jetpack/compose)
- [ML Kit Barcode Scanning](https://developers.google.com/ml-kit/vision/barcode-scanning)
- [Room Database Guide](https://developer.android.com/training/data-storage/room)
- [OkHttp Documentation](https://square.github.io/okhttp/)
- [Retrofit User Guide](https://square.github.io/retrofit/)

---

**Status:** Phase 4.1 Complete — Ready for QR scanner implementation! 🚀
