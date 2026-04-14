# CIPHER - Production AI Assistant Ecosystem

![CIPHER](https://img.shields.io/badge/phase-1-blue) ![Python](https://img.shields.io/badge/python-3.11+-blue) ![License](https://img.shields.io/badge/license-MIT-green)

A production-grade AI assistant with **full system control** on Windows/Linux desktop + Android companion app. Unified brain, shared memory, secure sync.

**Wake word:** *"Hey Cipher"*  
**Persona:** Sharp, concise, calmly confident — addresses you as "Sir"

---

## 🎯 Overview

CIPHER is a two-part ecosystem:

1. **Desktop Daemon (Python)** — Always-on service with full OS control, development tools, trading workflows
2. **Android Companion** — Remote control, voice commands, push alerts, shared memory (Phase 4+)

Both share the same **Claude Sonnet brain** and unified memory via encrypted sync.

---

## 📦 Phase 1: Core Desktop (COMPLETE)

✅ **Brain** — Claude Sonnet integration with tool-use  
✅ **Memory** — Hybrid ChromaDB (vector) + YAML (structured)  
✅ **Tools** — System introspection, process management, time/env  
✅ **Config** — YAML-driven, environment variable substitution  
✅ **Logging** — Structured loguru with daily rotation  
✅ **Audit** — Complete tool execution audit log  

**Text-mode operation** (voice I/O in Phase 2)

---

## 🚀 Quick Start

### Installation (Linux/macOS)

```bash
cd cipher/desktop
chmod +x install.sh
./install.sh
```

### Installation (Windows)

```powershell
cd cipher\desktop
powershell -ExecutionPolicy Bypass -File install.sh
```

### First Run

```bash
source venv/bin/activate  # Linux/macOS
# or: venv\Scripts\activate.bat  # Windows

python cipher.py
```

You'll see:
```
============================================================
CIPHER - Interactive Mode (Phase 1)
============================================================
Commands: 'help', 'status', 'exit'
============================================================

You: 
```

---

## 💬 Examples

```
You: What's my system info?
CIPHER: Hostname: yourpc | CPU: 8 cores | RAM: 16.2GB / 32.0GB | Disk: 512GB / 1TB

You: Top processes?
CIPHER: 
  • chrome: 2.1GB (6.2% RAM)
  • vscode: 1.8GB (5.4% RAM)
  • python: 0.9GB (2.7% RAM)
  ...

You: What time is it?
CIPHER: 2025-04-14 15:42:33 (Monday)

You: help
[Shows all available commands]

You: status
[Shows full system status]

You: exit
Goodbye, Sir.
```

---

## 🛠️ Configuration

Edit `config.yaml` before first run:

```yaml
api:
  anthropic:
    api_key: "${ANTHROPIC_API_KEY}"  # Set in .env
    model: "claude-sonnet-4-5"
    temperature: 0.7

memory:
  chromadb:
    persist_dir: "./data/chroma"  # Vector storage
  yaml:
    profile_path: "./data/user_profile.yaml"

logging:
  level: "INFO"  # DEBUG, INFO, WARNING, ERROR
  log_dir: "./logs"

user:
  name: "Sir"  # How CIPHER addresses you
  timezone: "UTC"
```

### Environment Variables

Copy `.env.example` → `.env` and fill in:

```bash
ANTHROPIC_API_KEY=sk-ant-...
```

Get your key: https://console.anthropic.com

---

## 📂 Project Structure

```
cipher/
├── desktop/
│   ├── cipher.py                   # Main entrypoint
│   ├── config.yaml                 # Configuration
│   ├── requirements.txt             # Dependencies
│   ├── install.sh / install.ps1     # Installers
│   │
│   ├── core/
│   │   ├── config.py               # Config loader
│   │   ├── logging_config.py        # Loguru setup
│   │   ├── memory.py               # ChromaDB + YAML storage
│   │   ├── brain.py                # Claude integration
│   │   └── tools.py                # Tool registry & base classes
│   │
│   ├── tools/
│   │   ├── system.py               # System info, processes
│   │   ├── [Phase 2+] voice.py
│   │   ├── [Phase 3+] dev.py
│   │   └── [Phase 3+] web.py
│   │
│   ├── server/                      # [Phase 3+] FastAPI sync
│   ├── ui/                          # [Phase 2+] Tray, HUD
│   └── io/                          # [Phase 2+] Voice, TTS
│
├── android/                         # [Phase 4+] Kotlin app
├── shared/
│   ├── docs/
│   │   ├── architecture.md          # System design
│   │   ├── API.md                   # REST/WebSocket API
│   │   └── PHASE_GUIDE.md           # Phase-by-phase roadmap
│   └── openapi.yaml                 # API schema
│
└── README.md                        # This file
```

---

## 🧠 Brain Architecture

CIPHER's reasoning engine:

```
User Input
    ↓
[Short-term Memory Buffer]
    ↓
[Claude Sonnet 4.5] (system prompt + recent context)
    ↓
Tool Use? (JSON schema)
    ├─ Yes → [Tool Registry] → Execute → Get result
    └─ No  → [Final Response]
    ↓
[Long-term Memory] (ChromaDB vector + YAML structured)
    ↓
Response
```

**System Prompt**: Defines persona (sharp, action-first), tool capabilities, and response style.

---

## 💾 Memory System

### Short-Term (Conversation Buffer)
- Last 20 turns kept in RAM
- Used for Claude context
- Clears on restart

### Long-Term (Persistent)
- **ChromaDB**: Vector embeddings for semantic search
- **YAML**: Structured user profile, patterns, journal
- Auto-summarized nightly

Example YAML profile:
```yaml
user:
  name: "Sir"
  timezone: "UTC"
patterns:
  trading_hours: {start: "09:30", end: "16:00"}
  work_hours: {start: "09:00", end: "17:00"}
context:
  current_project: "CIPHER"
  recent_files: [...]
```

---

## 🔧 Available Tools (Phase 1)

| Tool | Purpose |
|------|---------|
| `echo` | Test message echo |
| `system_info` | CPU, RAM, disk, OS info |
| `process_list` | Top N processes by memory |
| `get_time` | Current date/time |
| `get_env` | Non-sensitive environment vars |
| `network_info` | Network interfaces & status |

---

## 📋 Phase Roadmap

| Phase | Focus | Deadline |
|-------|-------|----------|
| **1** ✅ | Core brain + memory | Done |
| **2** | Voice I/O ("Hey Cipher" + TTS) | ~1 week |
| **3** | FastAPI sync server + Tailscale | ~2 weeks |
| **4** | Android app skeleton + QR pairing | ~3 weeks |
| **5** | Android voice + remote control | ~4 weeks |
| **6** | Trading workflows + scheduler | ~5 weeks |
| **7** | Polish (HUD, widgets, lock screen) | ~6 weeks |

---

## 🔐 Security

### Phase 1
- ✅ Audit logging of all tool execution
- ✅ Config-based destructive op confirmation toggle
- ⏳ [Phase 2] Voice authentication via speaker embeddings

### Phase 3+
- End-to-end encryption (libsodium)
- JWT auth + device pairing via QR
- Tailscale VPN tunnel (no port forwarding)

---

## 🐛 Logging & Debugging

Logs are saved to `./logs/`:

```
cipher_2025-04-14.log      # Daily rotation
cipher_errors_2025-04-14.log
logs/audit.log             # Tool execution audit
```

**View logs:**
```bash
tail -f logs/cipher_$(date +%Y-%m-%d).log
```

**Enable debug mode** in config.yaml:
```yaml
dev:
  debug_mode: true
```

---

## 📝 Troubleshooting

### Issue: "Anthropic API key not configured"
- Create `.env` file (copy `.env.example`)
- Add your API key: `ANTHROPIC_API_KEY=sk-ant-...`
- Get key: https://console.anthropic.com

### Issue: "ChromaDB persist error"
- Ensure `data/chroma/` directory is writable
- Run: `mkdir -p data/chroma logs`

### Issue: Python version not detected
- Install Python 3.11+: https://www.python.org/downloads/
- Verify: `python3 --version`

---

## 📦 Dependencies

See `requirements.txt` for complete list. Phase 1 installs:

- **anthropic** (0.42.0) — Claude API
- **chromadb** (0.5.5) — Vector database
- **pyyaml** (6.0.1) — Configuration
- **psutil** (6.1.0) — System info
- **loguru** (0.7.2) — Structured logging

Phase 2+ adds voice libraries (porcupine, faster-whisper, elevenlabs).

---

## 🤝 Contributing

All code is in `/cipher` workspace. Each phase builds on the previous.

**Before Phase 2**, you'll want:
1. Test Phase 1 thoroughly
2. Verify API keys are working
3. Check logs are writing correctly

---

## 📄 License

MIT License (TBD - customize as needed)

---

## 🎬 Next Steps

1. ✅ Complete Phase 1 installation
2. 🗣️ Test with sample commands
3. 📝 Check `logs/cipher_*.log` for execution details
4. 🚀 Phase 2: Voice I/O setup

**Questions?** Check `shared/docs/` for detailed architecture & phase guides.

---

**CIPHER v0.1-alpha | Built for Sir | 2025**
