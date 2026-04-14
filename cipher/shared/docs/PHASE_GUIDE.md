# Phase Implementation Guide

## Phase 1: Core Brain ✅ COMPLETE

**Deliverables:**
- [x] Configuration system (YAML + env vars)
- [x] Logging (loguru with rotation)
- [x] Memory system (ChromaDB + YAML)
- [x] Brain (Claude Sonnet integration)
- [x] Tool registry & base tools
- [x] Interactive REPL
- [x] Installation scripts
- [x] Documentation

**Files Created:**
```
desktop/
├── cipher.py                  # Main entry
├── config.yaml
├── .env.example
├── requirements.txt
├── install.sh / install.ps1
│
├── core/
│   ├── config.py             # Config loader
│   ├── logging_config.py      # Loguru setup
│   ├── memory.py             # ChromaDB + YAML
│   ├── brain.py              # Claude API
│   └── tools.py              # Tool registry
│
└── tools/
    └── system.py             # Basic system tools
```

**How to Test Phase 1:**

```bash
cd cipher/desktop
./install.sh
source venv/bin/activate
python cipher.py

# Try commands:
You: system_info
You: process_list
You: what time is it?
You: help
You: status
```

---

## Phase 2: Voice I/O 🚀 READY TO START

**Objectives:**
- Wake word detection ("Hey Cipher") via Porcupine
- Microphone capture with VAD (voice activity detection)
- STT: faster-whisper (GPU enabled)
- TTS: ElevenLabs API + pyttsx3 fallback
- Interrupt support (user can cut off mid-response)
- System tray (pystray) with state display

**New Files to Create:**
```
desktop/
├── io/
│   ├── wake_word.py          # Porcupine integration
│   ├── stt.py                # faster-whisper
│   ├── tts.py                # ElevenLabs + pyttsx3
│   └── vad.py                # Voice activity detection
│
├── ui/
│   └── tray.py               # pystray system tray
│
└── tools/
    └── audio.py              # Audio device control
```

**Configuration Changes:**
```yaml
voice:
  enabled: true          # Enable in config.yaml
  wake_word: "hey cipher"
  porcupine:
    access_key: ${PORCUPINE_ACCESS_KEY}
    sensitivity: 0.5
  stt:
    provider: "faster-whisper"
    device: "cuda"  # Use GPU if available
  tts:
    provider: "elevenlabs"
    elevenlabs:
      api_key: ${ELEVENLABS_API_KEY}
      voice_id: "21m00Tcm4TlvDq8ikWAM"  # Rachel
```

**New Dependencies:**
```txt
porcupine==3.0.1
faster-whisper==1.0.3
elevenlabs==0.2.29
pyaudio==0.2.13
pyttsx3==2.90
webrtcvad==4.1.1
pystray==0.19.4
```

**Implementation Steps:**

1. Set up microphone input with PyAudio
2. Implement Porcupine wake word detection
3. Integrate faster-whisper for STT
4. Add VAD to detect speech boundaries
5. Implement ElevenLabs TTS streaming
6. Add pyttsx3 offline fallback
7. Wire into Brain class (voice → text → voice loop)
8. Add system tray icon with state indicator
9. Test end-to-end wake-word → STT → Claude → TTS

**Testing Checklist:**
- [ ] Say "Hey Cipher" → wakes up
- [ ] Say "what's my system info?" → transcribed correctly
- [ ] Claude responds → audio plays back
- [ ] Interrupt by saying "Hey Cipher" again → stops current response
- [ ] Tray icon shows Listening/Thinking/Idle states
- [ ] Fallback to pyttsx3 if ElevenLabs key not set
- [ ] Handles background noise gracefully

---

## Phase 3: Sync Server & Mobile Setup 📡 PRE-PHASE

**Objectives:**
- FastAPI server on desktop (localhost:8000)
- WebSocket bidirectional comms
- JWT auth + device pairing via QR code
- Tailscale VPN tunnel (zero-trust)
- SQLite CRDT sync (automerge)
- FCM push notifications

**New Files to Create:**
```
desktop/server/
├── app.py                    # FastAPI app
├── auth.py                   # JWT + device pairing
├── sync_engine.py            # CRDT sync logic
├── websocket_handler.py       # WebSocket routing
└── models.py                 # Pydantic schemas

shared/
├── openapi.yaml              # API specification
└── sync_protocol.md          # CRDT sync protocol
```

**Architecture:**
```
       [Desktop CIPHER]          [Android Phone]
             ↓                          ↓
      [FastAPI Server]  ←→  [WebSocket Client]
       (localhost:8000)     + Tailscale overlay
             ↓
       [SQLite DB]
    (shared memory)
    + Automerge CRDT
             ↓
    [ChromaDB]  [YAML]
```

**Configuration:**
```yaml
server:
  enabled: true
  host: "127.0.0.1"
  port: 8000
  jwt_secret: ${CIPHER_JWT_SECRET}
  cors_origins: ["taiscale://*"]

sync:
  engine: "automerge"
  sqlite_db: "./data/cipher_sync.db"
  crdt_enabled: true
```

**New Dependencies:**
```txt
fastapi==0.115.0
uvicorn==0.30.0
websockets==14.1
sqlalchemy==2.0.30
automerge==0.7.0
pydantic==2.8.2
```

**QR Code Pairing Flow:**

```
1. User opens Android app
2. App: "Ready to pair"
3. User runs: python cipher.py --gen-pairing-code
4. Desktop shows: QR code + PIN
5. Android camera scans QR → device registered
6. Desktop sends: JWT token via secure channel
7. Both devices sync immediately
```

**Testing Checklist:**
- [ ] FastAPI server starts
- [ ] WebSocket connection from phone succeeds
- [ ] QR pairing flow works
- [ ] Messages sync bidirectionally
- [ ] Offline changes merge correctly (CRDT)
- [ ] FCM notifications arrive on phone
- [ ] Tailscale tunnel maintains connection

---

## Phase 4: Android App Skeleton 📱 PRE-PHASE

**Objectives:**
- Kotlin + Jetpack Compose UI
- MVVM architecture with Hilt DI
- Retrofit for HTTP + WebSocket
- Room database for local cache
- Firebase Cloud Messaging

**Files:**
```
android/
├── build.gradle.kts           # Project config
├── app/
│   ├── build.gradle.kts
│   └── src/main/java/com/cipher/
│       ├── ui/
│       │   ├── nav/           # Navigation
│       │   ├── screens/       # Composable screens
│       │   └── components/    # Reusable UI widgets
│       │
│       ├── data/
│       │   ├── local/         # Room database
│       │   ├── remote/        # Retrofit + WebSocket
│       │   └── repository/
│       │
│       ├── domain/            # Use cases
│       ├── di/                # Hilt modules
│       ├── sync/              # WebSocket client
│       ├── notifications/     # FCM handling
│       └── CipherApp.kt       # Application class
│
└── README.md
```

**Key Features (Phase 4):**
- Bottom navigation: Chat | Remote | Memory | Settings
- Chat screen connects to WebSocket
- Read-only memory browser
- Settings screen for device config

**Testing:**
- [ ] App launches without crashes
- [ ] WebSocket connection succeeds
- [ ] Chat messages appear (read from server)
- [ ] Settings persist

---

## Phase 5: Android Voice & Remote Control 🎤

**Additions:**
- On-device wake detection (Porcupine)
- Voice input + output (same as desktop)
- Remote command buttons (lock, pause music, etc.)
- Screenshot viewer
- Wake-on-LAN

**New Dependencies:**
- porcupine (Porcupine Kotlin SDK)
- google-cloud-speech (STT)
- google-cloud-texttospeech (TTS)

---

## Phase 6: Trading Workflows + Scheduler 📈

**New Tools:**
```
tools/
├── trading.py               # yfinance, CCXT
├── market_data.py           # News, calendar
├── journal.py               # Trade logging
└── alerts.py                # Threshold notifications
```

**Scheduled Tasks (APScheduler):**
```python
# 8:30 AM Monday-Friday: Pre-market briefing
scheduler.add_job(premarket_briefing, "cron", 
                  day_of_week="mon-fri", hour=8, minute=30)

# 4:30 PM: Post-close reflection
scheduler.add_job(postclose_reflection, "cron",
                  day_of_week="mon-fri", hour=16, minute=30)

# 10 PM: Nightly auto-summary
scheduler.add_job(auto_summary, "cron", hour=22)

# Every 5 min: Check price thresholds
scheduler.add_job(check_alerts, "interval", minutes=5)
```

---

## Phase 7: Polish & Optimization ✨

**Desktop:**
- HUD overlay (PyQt6, transparent, waveform display)
- Keyboard shortcuts (Ctrl+Shift+C for command)
- Gradio dashboard for log browsing
- System tray right-click menu

**Android:**
- Lock screen responses via Compose
- Home screen widget (portfolio quick-glance)
- Tasker integration (for power users)
- Pull-to-refresh on chat

---

## Dependency Installation by Phase

**Phase 1:**
```bash
pip install -r requirements.txt
```

**Phase 2:**
Uncomment voice dependencies in `requirements.txt` and:
```bash
pip install porcupine faster-whisper elevenlabs pyaudio pyttsx3 webrtcvad pystray
```

**Phase 3+:**
Add server & sync dependencies progressively.

---

## Key Metrics to Track

| Phase | Lines of Code | Files | Complexity |
|-------|----------------|-------|-----------|
| 1 | ~1500 | 13 | Low-Medium |
| 2 | +800 | +5 | Medium |
| 3 | +1200 | +6 | High |
| 4-5 | +3000 | +15 | Very High |
| 6-7 | +1000 | +8 | High |

---

## Development Tips

1. **Always run tests after Phase completion:**
   ```bash
   pytest tests/
   ```

2. **Use black for formatting:**
   ```bash
   black desktop/ --line-length 100
   ```

3. **Type checking with mypy:**
   ```bash
   mypy desktop/
   ```

4. **Environment isolation:**
   - Each developer: `.env` with their own API keys
   - Committed `.env.example` for reference

5. **Git commits per Phase:**
   - One large commit per Phase (not tiny ones)
   - Tag releases: `v0.1-phase1`, `v0.2-phase2`, etc.

---

## Rollback Plan

If a Phase fails:

1. Keep `.git` history clean
2. Each Phase is independent of V1.0
3. Can revert to last stable Phase
4. Example: Phase 2 voice fails? Roll back, Phase 3 can proceed

---

**Last Updated:** 2025-04-14  
**Current Phase:** 1 Complete, Ready for Phase 2  
**Estimated Total Timeline:** 6-8 weeks for MVP
