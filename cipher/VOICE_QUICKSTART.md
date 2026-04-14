# CIPHER Phase 2: Voice Mode Quick Start

**Status:** ✅ Ready to test  
**Requirements:** API keys for Porcupine + ElevenLabs

---

## 🚀 In 5 Minutes

### 1. Get Free API Keys

**Porcupine (Wake Word)** — 30 free detections/month:
```
https://console.picovoice.ai/
→ Create account
→ Create AccessKey
→ Copy to .env
```

**ElevenLabs (TTS)** — 10,000 free characters/month:
```
https://elevenlabs.io/app/home
→ Sign up
→ Get API key
→ Copy to .env
```

### 2. Update .env

```bash
cd cipher/desktop
nano .env  # or: code .env

# Add:
PORCUPINE_ACCESS_KEY=your_access_key_here
ELEVENLABS_API_KEY=your_api_key_here
```

### 3. Install Voice Dependencies

```bash
pip install -r requirements.txt
```

### 4. Enable Voice in Config

Edit `config.yaml`:

```yaml
voice:
  enabled: true  # Change from false to true
```

### 5. Launch Voice Mode

```bash
python cipher.py --voice
```

**You'll see:**
```
============================================================
CIPHER - Voice Mode (Phase 2)
============================================================
Listening for wake word: 'Hey Cipher'
Say 'exit' or 'bye cipher' to quit
============================================================
```

---

## 🎤 Using Voice Mode

### Step 1: Wake CIPHER
**Say:** "Hey Cipher"

**CIPHER:** (tray icon turns blue, listens to your command)

### Step 2: Give Command
**Say:** "What's my system info?"

**CIPHER:** (transcribes, processes, speaks response)

```
You (voice): What's my system info?
CIPHER (voice): Hostname: yourpc. CPU: 8 cores. RAM: 16.2 GB out of 32 GB.
```

### Step 3: New Command or Exit
**Say another command** or **say "exit"** to quit

---

## 🧪 Test Commands to Try

```
"What time is it?"
→ CIPHER speaks current date and time

"List audio devices"
→ Shows microphone and speaker options

"System status"
→ Shows CPU, RAM, disk usage

"What's my network info?"
→ Network interface details

"How many processes are running?"
→ Process statistics

"Set volume to 50%"
→ Controls system volume

"exit" or "bye cipher"
→ Quits voice mode
```

---

## 🔧 Configuration Tweaks

### Faster Response
Edit `config.yaml`:
```yaml
stt:
  model: "tiny"  # Faster but less accurate
```

### Better Accuracy
```yaml
stt:
  model: "small"  # More accurate but slower
```

### Different Voice
```yaml
tts:
  elevenlabs:
    voice_id: "21m00Tcm4TlvDq8ikWAM"  # Rachel (current)
    # Or try other IDs from https://elevenlabs.io/docs/api-reference/text-to-speech
```

### Offline Only (No ElevenLabs)
```yaml
tts:
  provider: "pyttsx3"
  fallback_provider: "pyttsx3"
```

---

## 🐛 If It Doesn't Work

### "Listening but no response"
- **Check:** Microphone is plugged in? `list_audio_devices` command
- **Check:** Not too loud/soft. Adjust microphone level

### "Wake word not detected"
- **Try:** Clear pronunciation: "**Hey CIPHER**"
- **Adjust:** `sentiment: 0.3` (more sensitive) in config.yaml

### "Transcription is wrong"
- **Try:** Speak slowly, clearly
- **Adjust:** Use `model: "base"` or larger in config

### "No audio output"
- **Check:** Speaker is not muted
- **Check:** `audio_volume` command
- **Fallback:** Should still work with pyttsx3

### "API keys rejected"
- **Verify:** Copy entire key (no spaces)
- **Test:** Visit the website with key to verify

---

## 📊 What's Happening

```
┌─────────────────────────────────────┐
│ You say something                   │
└────────────┬────────────────────────┘
             ↓
┌─────────────────────────────────────┐
│ Microphone captures audio           │
│ (PyAudio)                           │
└────────────┬────────────────────────┘
             ↓
┌─────────────────────────────────────┐
│ VAD filters silence                 │
│ (webrtcvad)                         │
└────────────┬────────────────────────┘
             ↓
┌─────────────────────────────────────┐
│ Porcupine detects "Hey Cipher"      │
│ (on-device, private)                │
└────────────┬────────────────────────┘
             ↓
┌─────────────────────────────────────┐
│ faster-whisper transcribes          │
│ (local speech-to-text)              │
└────────────┬────────────────────────┘
             ↓
┌─────────────────────────────────────┐
│ Claude Sonnet processes command     │
│ (your brain)                        │
└────────────┬────────────────────────┘
             ↓
┌─────────────────────────────────────┐
│ ElevenLabs or pyttsx3 speaks        │
│ text-to-speech                      │
└────────────┬────────────────────────┘
             ↓
┌─────────────────────────────────────┐
│ Speaker plays response              │
│ (PyAudio)                           │
└─────────────────────────────────────┘
```

---

## 💡 Pro Tips

1. **Say full sentences.** "What's my system info" works better than "system info"

2. **Wake word is case-insensitive.** "Hey Cipher", "hey cipher", "HEY CIPHER" all work

3. **VAD learns.** First few commands may not be detected if too quiet/noisy

4. **Pyttsx3 works offline.** If no ElevenLabs key, TTS automatically falls back

5. **Tray icon shows state:**
   - 🔵 Blue = Listening
   - 🟠 Orange = Thinking (Claude processing)
   - 🟢 Green = Speaking (TTS playing)
   - ⚫ Gray = Idle

---

## 📋 Performance Expectations

| Stage | Time |
|-------|------|
| Wake word detection | <50ms |
| Speech capture (2 sec) | 2 sec |
| STT transcription | 0.5-2 sec |
| Claude response | 0.5-1 sec |
| TTS synthesis | 0.5-2 sec |
| **Total (wake → audio)** | **~3-7 sec** |

*Faster on GPU. Slower on CPU or if model hasn't cached yet.*

---

## 🎯 Next Steps

1. ✅ Test voice mode
2. ✅ Try various commands
3. ⏳ Phase 3: Sync server + Android companion
4. ⏳ Phase 4-7: Advanced features

---

**Ready?** Say "Hey Cipher!" 🎤

```bash
python cipher.py --voice
```
