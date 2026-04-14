# CIPHER Android (Phase 4)

**State-of-the-art mobile AI companion app** — Syncs seamlessly with desktop brain via secure WebSocket protocol.

> Part of the CIPHER ecosystem: [Desktop Phase 1-3](../cipher/desktop) | Mobile Phase 4 | Trading Phase 5+

## ✨ Features

🎯 **Device Pairing**
- QR code scanning with ML Kit
- PIN-based verification
- Secure JWT token storage

💬 **Real-Time Chat**
- Live WebSocket connection to desktop
- Message history with CRDT sync
- Typing indicators (planned)

🎤 **Voice Interface**
- Speech-to-text (Android Speech Recognizer)
- Voice activity detection
- Natural language understanding via desktop brain

📱 **Offline-First**
- Local Room database (CRDT)
- Automatic sync when reconnected
- Conflict resolution (Last-Write-Wins)

🔒 **Security**
- Encrypted token storage (EncryptedSharedPreferences)
- TLS/HTTPS support
- JWT authentication on all requests

## 🚀 Quick Start

### Prerequisites
- Android Studio (latest)
- Android SDK 26+
- Gradle 8.0+

### Build

```bash
cd cipher-android
./gradlew build
./gradlew installDebug
```

For full setup guide, see [PHASE_4_SETUP.md](./PHASE_4_SETUP.md)

## 📦 Architecture

**Layer Architecture:**

```
┌─────────────────────┐
│   UI (Compose)      │  ← Pairing + Chat screens
│                     │
├─────────────────────┤
│  Features Layer     │  ← QR scanner, pairing logic
│                     │
├─────────────────────┤
│  Services Layer     │  ← Background sync service
│                     │
├─────────────────────┤
│  Repository Layer   │  ← Network + DB abstraction
│                     │
├─────────────────────┤
│  Data Layer         │  ← HTTP, WebSocket, Room DB
│                     │
└─────────────────────┘
```

**Key Modules:**

- `data/models/` — Moshi JSON schemas (mirror PyDantic server models)
- `data/network/` — OkHttp client, JWT interceptor, Retrofit API, WebSocket
- `data/sync/` — Room database, CRDT local engine
- `services/` — SyncService for background sync
- `features/pairing/` — QR code scanning
- `ui/pairing/` — Pairing screens (Compose)
- `ui/chat/` — Chat interface

## 🔌 Connectivity

**Server:** Phase 3 — FastAPI sync server  
**Protocol:** HTTP (REST) + WebSocket (real-time)  
**Auth:** JWT (stateless)  
**Sync:** CRDT (conflict-free)

**Endpoints Used:**

| Endpoint | Purpose |
|----------|---------|
| `GET /health` | Health check |
| `POST /api/pairing/request` | Exchange PIN for JWT |
| `GET /api/pairing/qrcode` | Get pairing QR |
| `POST /api/chat` | Send chat message |
| `WS /ws/{device_id}` | Real-time sync |
| `GET /api/devices` | List paired devices |

## 📊 Project Stats

- **Language:** Kotlin 1.9.20
- **Target SDK:** Android 34
- **Min SDK:** Android 26 (8.0+)
- **UI Framework:** Jetpack Compose 1.5.4
- **Database:** Room 2.6 (SQLite)
- **Build System:** Gradle 8.1.4

**Modules:**
- 11 Kotlin files (1,200+ lines)
- Data models, networking, UI, services
- Fully typed with Compose

## 🧪 Testing

Run on emulator or device:

```bash
./gradlew installDebug
adb logcat com.cipher.app:V
```

**Test Checklist:**
- [x] Project structure scaffolded
- [x] Gradle builds successfully
- [x] Models compile without errors
- [ ] QR scanner functional (in progress)
- [ ] Pairing flow end-to-end
- [ ] Chat message sending
- [ ] WebSocket reconnection
- [ ] Offline sync

## 🛣️ Roadmap

### Phase 4.1: Setup ✅ COMPLETE
- [x] Gradle + manifest
- [x] Core models + networking
- [x] Room database
- [x] UI scaffolding

### Phase 4.2: Pairing (IN PROGRESS)
- [ ] Finish QR scanner
- [ ] Implement pairing endpoint
- [ ] JWT token save/load

### Phase 4.3: Chat (TODO)
- [ ] WebSocket message sending
- [ ] Message history display
- [ ] Real-time updates

### Phase 4.4: Voice (TODO)
- [ ] Speech-to-text integration
- [ ] Voice input button
- [ ] Audio streaming

### Phase 4.5: Sync (TODO)
- [ ] Background service tuning
- [ ] Offline queue
- [ ] Conflict resolution UI

### Phase 4.6: Polish (TODO)
- [ ] App signing
- [ ] Release build
- [ ] Testing

## 📄 License

CIPHER is built for educational purposes.

## 🤝 Contributing

Part of larger CIPHER ecosystem project.

---

**Status:** Phase 4.1 Complete — Ready for QR implementation 🎯  
**Total Project:** Phases 1-4 = 30+ files, 4,500+ lines

See [PHASE_4_SETUP.md](./PHASE_4_SETUP.md) for detailed developer guide.
