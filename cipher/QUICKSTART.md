# CIPHER Quick Start - Phase 1

## 🎯 What Was Built

A production-grade AI assistant **brain** with:
- ✅ Claude Sonnet 4.5 integration with tool-use
- ✅ Hybrid memory (vector search + structured storage)
- ✅ Extensible tool system
- ✅ Production logging & audit trail
- ✅ Interactive REPL interface

**Location:** `/home/snakeeyes/Desktop/Jarvis/cipher/`

---

## ⚡ Getting Started (5 minutes)

### 1. Navigate to Desktop

```bash
cd ~/Desktop/Jarvis/cipher/desktop
```

### 2. Run Installer

**Linux/macOS:**
```bash
chmod +x install.sh
./install.sh
```

**Windows (PowerShell):**
```powershell
powershell -ExecutionPolicy Bypass -File install.ps1
```

### 3. Add Your API Key

The installer creates `.env`. Edit it:

```bash
nano .env
```

Add your Anthropic API key:
```
ANTHROPIC_API_KEY=sk-ant-YOUR_KEY_HERE
```

Get key: https://console.anthropic.com/api-keys

### 4. Launch CIPHER

```bash
source venv/bin/activate    # Linux/macOS
# or: venv\Scripts\activate.bat  # Windows

python cipher.py
```

You'll see the interactive REPL:

```
============================================================
CIPHER - Interactive Mode (Phase 1)
============================================================
Commands: 'help', 'status', 'exit'
============================================================

You:
```

---

## 💬 Try These Commands

```python
# System information
You: What's my system info?
CIPHER: Hostname: ... | CPU: 8 cores | RAM: 16.2GB / 32.0GB

# Process list
You: Show me the top processes
CIPHER: 
  • chrome: 2.1GB (6.2%)
  • vscode: 1.8GB (5.4%)
  ...

# Current time
You: What time is it?
CIPHER: 2025-04-14 15:42:33 (Monday)

# Built-in commands
You: help
[Shows all available tools]

You: status
[Shows system status + available tools]

You: exit
Goodbye, Sir.
```

---

## 📁 Project Structure

```
cipher/
├── desktop/
│   ├── cipher.py           ← Main executable
│   ├── config.yaml         ← Configuration
│   ├── requirements.txt     ← Python packages
│   ├── .env.example        ← Environment template
│   ├── install.sh/.ps1     ← Installers
│   │
│   ├── core/
│   │   ├── brain.py        ← Claude integration
│   │   ├── memory.py       ← Long-term storage
│   │   ├── config.py       ← Config loader
│   │   ├── logging_config.py
│   │   └── tools.py        ← Tool registry
│   │
│   └── tools/
│       └── system.py       ← System tools
│
├── shared/docs/
│   ├── architecture.md     ← System design
│   ├── PHASE_GUIDE.md      ← Phase roadmap
│   └── openapi.yaml        ← API spec (Phase 3+)
│
└── README.md               ← Full documentation
```

---

## 🔧 Configuration

**config.yaml sections:**

```yaml
api:
  anthropic:
    model: "claude-sonnet-4-5"      # AI model
    temperature: 0.7                 # Creativity (0-1)

memory:
  chromadb:
    persist_dir: "./data/chroma"     # Vector DB location
  yaml:
    profile_path: "./data/user_profile.yaml"

logging:
  level: "INFO"                       # INFO, DEBUG, WARNING, ERROR
  log_dir: "./logs"

user:
  name: "Sir"                         # How Claude addresses you
```

---

## 📊 Available Tools (Phase 1)

| Tool | Description | Example |
|------|-------------|---------|
| `echo` | Test message | "Echo hello" |
| `system_info` | CPU, RAM, disk, OS | "Show system info" |
| `process_list` | Top processes | "What's using memory?" |
| `get_time` | Current date/time | "What time is it?" |
| `get_env` | Environment vars | "Show my environment" |
| `network_info` | Network status | "Network info" |

---

## 📝 Logs & Debugging

**Logs location:** `./logs/`

```bash
# View today's logs
tail -f logs/cipher_$(date +%Y-%m-%d).log

# View errors only
tail -f logs/cipher_errors_$(date +%Y-%m-%d).log

# View tool audit trail
tail logs/audit.log
```

**Enable debug mode** in config.yaml:
```yaml
dev:
  debug_mode: true  # Verbose logging
```

---

## 🚀 Next: Phase 2 (Voice I/O)

When ready for Phase 2:
- Get Porcupine key: https://console.picovoice.ai
- Get ElevenLabs key: https://elevenlabs.io
- See: `shared/docs/PHASE_GUIDE.md` for Phase 2 instructions

---

## ❓ Troubleshooting

### Issue: "API key not configured"
→ Check `.env` file has `ANTHROPIC_API_KEY=sk-ant-...`

### Issue: "ChromaDB error"
→ Ensure `data/` directory exists: `mkdir -p data/chroma logs`

### Issue: Python not found
→ Install Python 3.11+: https://www.python.org

### Issue: Permission denied on install.sh
→ Run: `chmod +x install.sh && ./install.sh`

---

## 📞 Support

- **Architecture details:** `shared/docs/architecture.md`
- **Phase roadmap:** `shared/docs/PHASE_GUIDE.md`
- **Main README:** `../../README.md`

---

## 🎓 How It Works (30-second overview)

```
You type → Claude API (with tools available)
         ↓
Claude decides: use a tool or just respond?
         ↓
If tool → Execute (e.g., system_info) → Pass result back to Claude
         ↓
Claude generates final response
         ↓
Response appears + saved to memory (ChromaDB + YAML)
```

---

**Version:** 0.1-alpha (Phase 1)  
**Status:** ✅ Production-ready core  
**Next milestone:** Phase 2 (Voice) - ~1 week  

🎉 **Happy commanding, Sir!**
