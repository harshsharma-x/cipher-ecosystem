# CIPHER Architecture & Design

## System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    CIPHER ECOSYSTEM                         │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────────────┐              ┌──────────────────┐   │
│  │  DESKTOP DAEMON  │◄─────────────►│  ANDROID APP     │   │
│  │  (Python)        │   WebSocket   │  (Kotlin)        │   │
│  │                  │   + JWT       │                  │   │
│  │ • Brain (Claude) │   + TLS       │ • Voice UI       │   │
│  │ • Memory (Hybrid)│               │ • Remote Control │   │
│  │ • Tools (30+)    │               │ • Sync Cache     │   │
│  │ • Scheduler      │               │ • Notifications  │   │
│  │ • Voice I/O      │               │                  │   │
│  └──────────────────┘               └──────────────────┘   │
│          ▲                                     ▲             │
│          │                          Tailscale │             │
│          └──────────────────────────────────────────┘       │
│                   (FastAPI Server)                          │
│                   • WebSockets                              │
│                   • CRDT Sync (SQLite)                      │
│                   • FCM Push                                │
│                   • JWT Auth + QR Pairing                   │
└─────────────────────────────────────────────────────────────┘
```

---

## Phase 1: Core Brain (COMPLETE)

### Components

#### 1. Configuration System (`core/config.py`)
```python
Config
├── YAML loader with env substitution
├── Dot-notation access (e.g., config.get("api.anthropic.model"))
├── Singleton pattern for global access
└── Support for: Anthropic, Ollama, Voice, Server, Security
```

#### 2. Logging (`core/logging_config.py`)
```python
setup_logging()
├── Console: colored output (DEBUG/INFO/WARNING/ERROR)
├── File: daily rotation with compression
├── Errors: separate error log
└── Retention: configurable days (default 30)
```

#### 3. Memory System (`core/memory.py`)

**Long-term (Persistent)**
```python
Memory
├── ChromaDB (vector search)
│   └── Collection: "cipher_memories"
│       └── Embedding: "nomic-embed-text" (local, CPU-efficient)
└── YAML storage
    ├── user_profile.yaml (user data, preferences, patterns)
    └── conversation_history.yaml (last 100 turns)
```

**Short-term (Session)**
```python
ShortTermMemory
└── Buffer: last 20 turns (configurable)
    └── Used as context for Claude API
```

#### 4. Brain (`core/brain.py`)

```python
Brain
├── Model: claude-sonnet-4-5
├── System Prompt: defines persona, capabilities, tone
├── Tool Definitions: auto-generated from tool registry
├── Context Building: recent 20 turns from memory
├── Sync Tool Execution: Claude tool-use → execute → resume
├── Methods:
│   ├── think(user_input) → response [blocking]
│   ├── think_async(user_input) → response [async/await]
│   └── _process_response() → handles tool-use chain
└── Fallback: logs errors, returns error message gracefully
```

#### 5. Tool System (`core/tools.py`, `tools/system.py`)

```python
BaseTool (abstract)
├── name: str
├── description: str (for Claude)
├── execute(**kwargs) → Any
└── Used as: tool registry + audit logging

ToolRegistry
├── register(tool) / unregister(tool_name)
├── get_tools() → all registered tools
├── execute_tool(tool_name, params) → result
│   └── Audit log every execution
└── Audit format: JSON per line
    ├── timestamp
    ├── tool name
    ├── params
    ├── status (SUCCESS/ERROR)
    └── result (truncated)
```

**Phase 1 Tools:**
- `echo` — Test
- `system_info` — CPU, RAM, disk, OS
- `process_list` — Top N processes
- `get_time` — Date/time
- `get_env` — Environment variables
- `network_info` — Network interfaces

---

## Execution Flow

### Normal Query

```
User input: "What's my system info?"
    ↓
[append to short-term buffer]
    ↓
[build message history from memory (last 20 turns)]
    ↓
[construct tool definitions from registry]
    ↓
Claude API call:
  • model: "claude-sonnet-4-5"
  • messages: [system, recent 20 turns + new user input]
  • tools: [system_info, process_list, get_time, ...]
  • temperature: 0.7
  • max_tokens: 4096
    ↓
Claude decides:
  ├─ Call tool (system_info)? → YES
  │  ├─ Tool spec: {"type": "object", "properties": {...}}
  │  └─ Claude returns: {"tool_use": "system_info", "id": "...", "input": {}}
  │      ↓
  │      [execute system_info tool]
  │      ↓
  │      [format tool result as user message]
  │      ↓
  │      [Claude API call again with tool result]
  │      ↓
  │      Claude generates: "Hostname: yourpc, RAM: 16GB/32GB..."
  │
  └─ Or just text response? → returns directly

    ↓
[extract final text from Claude response]
    ↓
[append assistant response to memory]
    ↓
Return to user
```

---

## Memory Lifecycle

### Session Start
```
cipher.py launched
    ↓
Load config.yaml
    ↓
Initialize ChromaDB client (connect to ./data/chroma)
    ↓
Initialize YAML storage (load or create profile & history)
    ↓
Build system prompt (personalized with user name)
    ↓
Ready for commands
```

### During Session
```
Each turn:
  1. User input entered
  2. Added to short-term buffer
  3. Added to YAML conversation_history.yaml (last 100 turns)
  4. ChromaDB memory search triggered (if relevant features added)
  5. Claude responds
  6. Response added to both buffers
  7. Audit logged if tool was used
```

### Session End / Shutdown
```
Graceful shutdown:
  1. Write final memory state to YAML
  2. Close ChromaDB connection
  3. Flush audit log
  4. Close log files
```

### Nightly Auto-Summary (Phase 2 Scheduler)
```
Scheduled at 22:00 (configurable):
  1. Read last 100 conversation turns
  2. Call Claude: "Summarize today's interactions"
  3. Add summary to memory with metadata
  4. Vector embed in ChromaDB
  5. Rotate conversation_history.yaml
```

---

## Configuration & Initialization

### config.yaml Structure

```yaml
api:
  provider: anthropic|ollama
  anthropic:
    api_key: ${ANTHROPIC_API_KEY}
    model: claude-sonnet-4-5
    temperature: 0.7
    max_tokens: 4096

memory:
  type: hybrid
  chromadb:
    persist_dir: ./data/chroma
    collection_name: cipher_memories
    embedding_model: nomic-embed-text
  yaml:
    profile_path: ./data/user_profile.yaml
    history_path: ./data/conversation_history.yaml

logging:
  level: INFO|DEBUG|WARNING|ERROR
  log_dir: ./logs
  max_file_size: 10485760
  retention_days: 30

security:
  auth_required: true
  confirm_destructive: true
  audit_log_path: ./logs/audit.log

user:
  name: "Sir"
  timezone: "UTC"
  persona:
    tone: "sharp, concise, calmly confident"
    style: "action-first"

dev:
  debug_mode: false
  mock_tools: false
```

### Environment Variables (.env)
```
ANTHROPIC_API_KEY=sk-ant-...
PORCUPINE_ACCESS_KEY=...
ELEVENLABS_API_KEY=...
CIPHER_JWT_SECRET=...
```

---

## Error Handling

### Graceful Degradation

```python
if api_error:
    # Try Ollama as fallback (if configured)
    use_ollama_local()
else if network_error:
    # Return error message
    "Claude API timeout. Check internet."
else:
    # Log and notify user
    logger.error(e)
    return "Error: [specific message]"
```

### Audit Trail
Every failure is logged:
```json
{"timestamp": "2025-04-14T10:30:45", "tool": "system_info", "status": "ERROR", "result": "Permission denied"}
```

---

## Security Considerations

### Phase 1
- ✅ Config-based permission checks
- ✅ Complete audit logging
- ✅ API key stored in .env (not in code)
- ⚠️ No tool execution confirmation yet (Phase 2)

### Phase 2
- Destructive operations (delete, shutdown) require voice confirmation
- Voice authentication via speaker embeddings (Resemblyzer)
- Rate limiting on API calls

### Phase 3+
- E2E encryption (libsodium box)
- JWT auth + device pairing via QR code
- Tailscale zero-trust networking
- Request signing

---

## Performance Characteristics

### Startup
- Cold start: ~3-5 seconds (ChromaDB init)
- Warm start: ~0.5 seconds

### API Call Latency
- Simple query (no tools): ~500ms-1s
- With tool execution: +100-500ms per tool

### Memory Usage
- Base: ~150-200 MB (Python + ChromaDB)
- Per 1000 memories: +50 MB
- Recommended: 4GB+ RAM for smooth operation

### Disk Usage
- ChromaDB: ~1-2 MB per 1000 memories
- Logs: ~10-50 MB/month (with rotation)
- YAML histories: ~500 KB per 10k turns

---

## Testing

Phase 1 testing checklist:

- [ ] Config loads correctly
- [ ] Logging initializes without errors
- [ ] ChromaDB creates/loads database
- [ ] YAML profile loads/saves
- [ ] Claude API responds to query
- [ ] Tools execute and return results
- [ ] Audit log writes entries
- [ ] Interactive REPL works
- [ ] Help/status commands display correctly
- [ ] Error handling degrades gracefully

---

## Next Phases Overview

| Phase | Component | Dependencies |
|-------|-----------|--------------|
| 2 | Voice I/O | Requires Phase 1 complete |
| 3 | Sync Server | Requires Phases 1-2 |
| 4 | Android App | Requires Phase 3 |
| 5 | Mobile Voice | Requires Phase 4 |
| 6 | Workflows | Requires all above |
| 7 | Polish | Final optimizations |

---

**Last Updated:** 2025-04-14  
**Phase:** 1 (Core Complete)  
**Version:** 0.1-alpha
