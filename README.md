<p align="center"><img src="docs/logo.png" width="220" alt="RAWI"></p>

<h1 align="center">RAWI</h1>

<p align="center"><strong>Speak your intent. Get a production-ready prompt.</strong><br>Hold a key, say what you need, and the optimized prompt lands wherever your cursor is — on any Mac app.</p>

<p align="center">
  <code>DeepSeek</code> · <code>FastAPI</code> · <code>LangGraph</code> · <code>Swift / AppKit</code> · <code>Deepgram</code>
</p>

---

RAWI transforms raw voice input into structured, high-quality prompts using a two-step meta-prompting engine. You talk naturally about what you need; the system analyzes your intent, sizes the output to match how complex the ask actually is, and architects a prompt ready to paste into any LLM — no window to switch to, no copy-paste.

## How It Works

```
🎤 "Necesito que analices mi código Python buscando bugs
    de seguridad y me des ejemplos de cómo arreglarlos"
                           ↓
              ┌─────────────────────────────┐
              │  INTENT ANALYST             │
              │  (deepseek-flash)           │
              │  Objective, Domain, Language│
              │  + Complexity Tier (1-3)    │
              └─────────┬───────────────────┘
                        ↓
              ┌─────────────────────────────┐
              │  PROMPT ARCHITECT           │
              │  (deepseek-flash)           │
              │  Scaffolding sized to tier: │
              │  direct answer → full       │
              │  CO-STAR + CoT + few-shot   │
              └─────────┬───────────────────┘
                        ↓
              📋 A prompt no more elaborate
                 than the request warrants —
                 pasted directly into your
                 focused app via a global fn
                 hotkey, system-wide
```

## Key Features

- **Omnipresent capture.** Hold `fn` in any app — terminal, IDE, browser, email — and speak. No window to open first.
- **Right-sized prompts.** A complexity-tiered Analyst decides how much structure the request actually earns, instead of maximizing every output into a CO-STAR mega-prompt (see [SPECS.md](./SPECS.md) Decision Log).
- **System-wide paste, not clipboard roulette.** The result is typed directly into whatever's focused via macOS Accessibility — synthetic key events for short text, clipboard+⌘V with restore for long text.
- **Live visual feedback.** A borderless HUD (menu-bar + floating waveform indicator) shows listening/thinking/done states without stealing focus.
- **Local-first where it counts.** Audio is a temp file, deleted right after upload; the macOS client itself ships zero telemetry.

---

## Current Status

| Component | State | Notes |
|-----------|-------|-------|
| 🐍 **Backend (FastAPI)** | ✅ Working | `/process-audio`, `/improve-prompt`, `/analyze-speech` |
| 🎤 **Deepgram STT** | ✅ Working | Nova-2, auto language detection, word-level timestamps |
| 🤖 **LangGraph Agent** | ✅ Working | 2-node: Analyst → Architect, with complexity-tiered CO-STAR scaffolding |
| 🍎 **macOS Client (`PromptVoiceAgent`)** | ✅ Working | Global hotkey (fn), Accessibility paste, menu bar HUD — see `macos-client/PromptVoiceAgent/` |
| 🐘 **PostgreSQL** | ✅ Running | Schema defined, connected, not yet used by app |
| 🔴 **Redis** | ✅ Running | Connected, not yet used by app |
| 🐳 **Docker Compose** | ✅ Working | Full stack with health checks |
| 📊 **Speech Analysis** | ✅ Working | Diction scoring (pauses, fillers, structure) |

> **Honest assessment:** The backend pipeline works end-to-end, on DeepSeek (`deepseek-flash`) by default. The macOS client (`macos-client/PromptVoiceAgent`) captures voice from any app via a global hotkey and pastes the optimized prompt back into whatever's focused — no window to switch to. See [SPECS.md](./SPECS.md) for the technical roadmap and open items (screen-context reading, persistent memory).

---

## Quick Start

### Prerequisites

- Docker Desktop — installed **and running** (this trips people up more than anything else in this guide)
- Deepgram API key ([console.deepgram.com](https://console.deepgram.com)) — free tier is enough to try it
- DeepSeek API key ([platform.deepseek.com](https://platform.deepseek.com/api_keys)) — powers the meta-prompting engine

### 1. Clone & Configure

```bash
git clone https://github.com/dasalazarr/rawi.git
cd rawi
cp .env.example .env
```

Edit `.env` with your credentials:

```bash
DB_PASSWORD=your_secure_password
REDIS_PASSWORD=your_secure_password
DEEPGRAM_API_KEY=your_deepgram_key
DEEPSEEK_API_KEY=your_deepseek_key
JWT_SECRET=your_jwt_secret
```

`OPENAI_API_KEY` in `.env.example` is optional — nothing in the code path uses it today.

### 2. Start the Backend

```bash
docker compose up -d
```

This launches:
- **PostgreSQL** on port 5432
- **Redis** on port 6379
- **FastAPI API** on port 8000
- **Adminer** (DB UI) on port 8080 (debug profile only)

### 3. Verify

```bash
curl http://localhost:8000/health
```

Expected:
```json
{
  "api": "healthy",
  "database": "connected",
  "redis": "connected"
}
```

### 4. Test the Pipeline

```bash
# Transcribe audio
curl -X POST http://localhost:8000/process-audio \
  -F "file=@your_audio.m4a"

# Generate meta-prompt from text
curl -X POST http://localhost:8000/improve-prompt \
  -H "Content-Type: application/json" \
  -d '{"transcript": "Write a Python script that scrapes news headlines and sends them to Slack"}'

# Analyze speech quality
curl -X POST http://localhost:8000/analyze-speech \
  -F "file=@your_audio.m4a"
```

### 5. macOS Client (the omnipresent agent)

```bash
cd macos-client/PromptVoiceAgent
./build.sh
open build/PromptVoiceAgent.app
```

No Xcode needed — pure SwiftPM. Grant Microphone and Accessibility when prompted, then hold **fn** anywhere on your Mac, speak, and release: the optimized prompt gets typed into whatever app is focused. The client talks to `http://localhost:8000`.

---

## Architecture

```
promp-architect/
├── backend/                    # Python FastAPI server
│   ├── main.py                 # API endpoints & middleware
│   ├── transcription.py        # Deepgram STT integration
│   ├── oratorium_analysis.py   # Speech quality analysis engine
│   └── agent/
│       ├── graph.py            # LangGraph 2-node meta-prompting pipeline
│       └── prompts.py          # System prompts (Analyst + Architect)
│
├── macos-client/                # Swift/AppKit menu-bar agent (no Xcode project — SwiftPM)
│   └── PromptVoiceAgent/
│       ├── Sources/PromptVoiceAgent/
│       │   ├── AppDelegate.swift        # orchestrates hotkey -> record -> pipeline -> paste
│       │   ├── HotkeyMonitor.swift      # global fn hold-to-talk (vendored from Pyanov/frog, MIT)
│       │   ├── Paster.swift             # types/pastes into the focused app (vendored from frog)
│       │   ├── FloatingIndicator.swift  # Wispr-Flow-style HUD with a live waveform
│       │   └── AudioRecorder.swift / NetworkService.swift / StatusBar.swift / Permissions.swift
│       └── build.sh                     # swift build -> build/PromptVoiceAgent.app
│
├── agents/                     # Multi-agent system (planned)
│   └── analytics_agent/       # (empty — pending implementation)
│
├── scripts/
│   └── init-db.sql            # PostgreSQL schema initialization
│
├── docs/
│   ├── technical-architecture.md   # Detailed system design
│   └── product-roadmap.md         # Feature dependency graph
│
├── SPECS.md                   # ← Technology decisions & comparisons
├── CHANGELOG.md               # Release history
├── agents.md                  # Multi-agent system specification
├── CONTRIBUTING.md            # Dev setup, tests, PR process
├── SECURITY.md                # How to report vulnerabilities
├── LICENSE                    # MIT
├── docker-compose.yml         # Full stack orchestration
└── .env.example               # Environment variables template
```

---

## Tech Stack

| Layer | Current | Target |
|-------|---------|--------|
| **STT** | Deepgram Nova-2 (cloud, HTTP batch) | Deepgram Nova-3 (WebSocket stream) + Whisper local (offline) |
| **LLM** | DeepSeek `deepseek-flash` (cloud) | + Qwen 2.5 32B (local, offline mode) |
| **TTS** | Not implemented | Kokoro-82M (local) + ElevenLabs Flash (cloud) |
| **VAD** | Manual button press | Silero VAD v5 (automatic) |
| **Transport** | HTTP multipart upload | WebSocket (WSS) |
| **Backend** | FastAPI + uvicorn | FastAPI + WebSocket handlers |
| **Client** | Swift/AppKit menu-bar agent (macOS) | + Rust/Tauri (Windows, planned) |
| **DB** | PostgreSQL 15 (connected, unused) | PostgreSQL 15 (active storage) |
| **Cache** | Redis 7 (connected, unused) | Redis 7 (prompt cache, sessions) |
| **Orchestration** | Docker Compose | Docker Compose → Kubernetes (at scale) |

> Full comparative analysis with pros/cons for every decision: **[SPECS.md](./SPECS.md)**

---

## API Reference

### `POST /process-audio`

Upload an audio file for transcription.

**Request:** `multipart/form-data` with `file` field (WAV, M4A, MP3)  
**Response:**
```json
{
  "message": "Success",
  "filename": "recording.m4a",
  "transcription": "Write a Python script that..."
}
```

### `POST /improve-prompt`

Transform raw text into a structured meta-prompt.

**Request:**
```json
{
  "transcript": "Your raw text or voice transcription",
  "context": "Optional IDE context"
}
```

**Response:**
```json
{
  "original_transcript": "Your raw text...",
  "improved_prompt": "# Context\nYou are an expert...\n\n# Objective\n..."
}
```

### `POST /analyze-speech`

Upload audio for speech quality analysis (diction, pauses, structure).

**Request:** `multipart/form-data` with `file` field  
**Response:**
```json
{
  "transcription": "...",
  "speech_analysis": {
    "overall_score": 78,
    "silence": { "score": 85, "words_per_minute": 142.3 },
    "diction": { "score": 72, "filler_count": 3 },
    "structure": { "score": 70, "has_opening": true }
  },
  "coaching_report": "Score general: 78/100..."
}
```

### `GET /health`

System health check (API + PostgreSQL + Redis).

---

## Development

### Backend (Python)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### macOS Client (Swift)

```bash
cd macos-client/PromptVoiceAgent
./build.sh              # swift build -c release, assembles build/PromptVoiceAgent.app
open build/PromptVoiceAgent.app
```

No Xcode project — pure SwiftPM (`swift build` also works directly while iterating on `Sources/PromptVoiceAgent/`). Grant Microphone and Accessibility when prompted.

### Docker (Full Stack)

```bash
# Start all services
docker compose up -d

# View logs
docker compose logs -f api

# Database UI (debug mode)
docker compose --profile debug up adminer

# Stop everything
docker compose down
```

---

## Roadmap

| Phase | Timeline | Focus | Key Deliverable |
|-------|----------|-------|-----------------|
| **Step 0** | Weeks 1-2 | Close MVP gaps | End-to-end pipeline working (Swift → Backend → Response) |
| **Step 1** | Weeks 3-4 | Real-time voice | WebSocket transport + Silero VAD + optional local STT |
| **Step 2** | Month 2 | Streaming UX | LLM streaming + SSE + real-time UI updates (<1s perceived) |
| **Step 3** | Month 3-4 | Offline mode | Local LLM (Qwen/Llama) + full offline stack |
| **Step 4** | Month 4-6 | Intelligence layer | Multi-agent system (Analytics, Community, Marketing) |

> Detailed evolution plan with per-step architecture diagrams: see the analysis artifacts.
> Technology decisions with full comparative matrices: **[SPECS.md](./SPECS.md)**

---

## Key Documents

| Document | Purpose |
|----------|---------|
| [SPECS.md](./SPECS.md) | Technology decisions with pros/cons for every layer |
| [CHANGELOG.md](./CHANGELOG.md) | Release history and version tracking |
| [agents.md](./agents.md) | Multi-agent system architecture specification |
| [docs/technical-architecture.md](./docs/technical-architecture.md) | Detailed system design and infrastructure |
| [docs/product-roadmap.md](./docs/product-roadmap.md) | Feature dependency graph and timeline |
| [docs/intent-philosophy.md](./docs/intent-philosophy.md) | The design rationale behind the Analyst/Architect intent model |
| [CONTRIBUTING.md](./CONTRIBUTING.md) | Dev setup, running tests, PR process |
| [SECURITY.md](./SECURITY.md) | How to report vulnerabilities |

---

## License

MIT — see [LICENSE](./LICENSE).

**Contact:** @dasalazarr
