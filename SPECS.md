# SPECS.md — Technical Specifications & Technology Decisions

> **PromptVoice Architect** · Voice-to-Prompt Intelligence Platform  
> Last updated: August 2026 · Version 3.0

---

## Philosophy

Every technology choice in this document follows three principles:

1. **Ship the obvious thing first.** Don't optimize what doesn't exist yet.
2. **Swap, don't rewrite.** Architecture must allow replacing any component without touching the rest.
3. **Local-first is a feature, not a compromise.** Privacy and offline capability are competitive advantages, not fallbacks.

---

## System Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                    macOS Client (Swift)                       │
│                                                              │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐ │
│  │AudioCapt.│→ │ VAD      │→ │Transport │→ │ UI / MVVM    │ │
│  │AVFound.  │  │ Silero   │  │ WebSocket│  │ SwiftUI      │ │
│  └──────────┘  └──────────┘  └──────────┘  └──────────────┘ │
└──────────────────────┬───────────────────────────────────────┘
                       │ WSS (audio chunks)
                       ▼
┌──────────────────────────────────────────────────────────────┐
│                    Backend (Python)                           │
│                                                              │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────┐ │
│  │ STT      │→ │ LLM      │→ │ TTS      │→ │ State        │ │
│  │ Engine   │  │ Meta-    │  │ Engine   │  │ PostgreSQL   │ │
│  │          │  │ Prompt   │  │ (future) │  │ + Redis      │ │
│  └──────────┘  └──────────┘  └──────────┘  └──────────────┘ │
└──────────────────────────────────────────────────────────────┘
```

Each box is a **replaceable module**. The interfaces between them are the contract; the implementations are swappable.

---

## Layer 1: Voice Activity Detection (VAD)

### What it does
Detects when the user starts and stops speaking. Without it, we send silence to STT (waste of compute/money) and the user must manually press a button.

### Comparative Analysis

| Engine | Latency/frame | Accuracy | Size | Platforms | License |
|--------|--------------|----------|------|-----------|---------|
| **Silero VAD v5** | <1ms / 30ms frame | >95% in noise | 2MB | All (ONNX) | MIT |
| WebRTC VAD | <0.5ms / 10ms frame | ~85% | <1MB | All (C/C++) | BSD |
| Picovoice Cobra | <1ms / 30ms frame | ~93% | 5MB | All | Commercial |

### Verdict: **Silero VAD v5**

| ✅ Pros | ❌ Cons |
|---------|---------|
| Industry standard for voice agents | Requires ONNX runtime dependency |
| Language-independent | Not pre-built into Swift (need bridging) |
| MIT licensed, zero cost | 30ms frame minimum (vs 10ms for WebRTC VAD) |
| Used by HF speech-to-speech in production | |
| Configurable silence threshold | |

**Configuration:**
```
Frame duration:     30ms
Silence threshold:  300ms continuous → end of utterance
CPU overhead:       ~5% single core
Memory:             ~10MB loaded
```

**Migration path:** Already the default in `speech-to-speech`. If we integrate S2S, we get this for free.

---

## Layer 2: Speech-to-Text (STT)

### What it does
Converts audio signal to text. This is the first and most latency-critical step — every millisecond here is felt directly by the user.

### Comparative Analysis

| Provider | Latency | WER (EN) | WER (Multi) | Cost/hr | Streaming | Local | Languages |
|----------|---------|----------|-------------|---------|-----------|-------|-----------|
| **Deepgram Nova-3** | <250ms | 5.3% | 7.1% | $0.46 | ✅ WebSocket | On-Prem option | 36+ |
| **Deepgram Nova-2** *(current)* | 250-300ms | 8.4% | 10.5% | $0.26 | ✅ WebSocket | On-Prem option | 45+ |
| **Whisper local** (`faster-whisper` large-v3-turbo) | 100-250ms | 5.8% | 7.8% | **$0.00** | VAD+chunking | ✅ Native | 99+ |
| **Whisper MLX** (Apple Silicon) | 150-300ms | 5.8% | 7.8% | **$0.00** | VAD+chunking | ✅ Native | 99+ |
| OpenAI Whisper API | 1000-2500ms | 5.4% | 7.2% | $0.36 | ❌ Batch only | ❌ | 99+ |
| Google Cloud Speech v2 | 250-400ms | 6.1% | 7.5% | $0.96-1.44 | ✅ gRPC | Hybrid | 120+ |
| AssemblyAI Universal-2 | 300-450ms | 6.5% | 8.2% | $0.39-0.54 | ✅ WebSocket | ❌ | 99+ |
| Azure Speech | 200-350ms | 6.2% | 7.9% | $0.60 | ✅ WebSocket | Container | 100+ |
| **Parakeet TDT** (NVIDIA) | 200-350ms | 5.5% | — | **$0.00** | Chunking | ✅ CUDA/MLX | EN focused |

### Verdict: **Dual-mode — Deepgram Nova-3 (cloud) + Whisper local (offline)**

#### Cloud Mode: Deepgram Nova-3

| ✅ Pros | ❌ Cons |
|---------|---------|
| Best-in-class streaming latency (<250ms) | Costs $0.46/hr per user |
| Native code-switching (ES↔EN mid-sentence) | Requires internet |
| Smart formatting, punctuation, auto-language | API dependency risk |
| WebSocket native = real-time partial transcripts | Privacy: audio leaves device |
| Production battle-tested | |

#### Local/Offline Mode: Whisper (faster-whisper / MLX)

| ✅ Pros | ❌ Cons |
|---------|---------|
| $0.00 operational cost | No native streaming (needs VAD+chunking) |
| 99+ languages | First load downloads ~3GB model |
| Better WER than Nova-2 | Requires GPU or Apple Silicon for real-time |
| 100% private — audio never leaves device | Higher complexity (VAD integration) |
| Apple Silicon optimized via MLX | CPU-only is too slow for real-time |

**Why not just one?**
- Deepgram is superior for real-time streaming UX (partial transcripts as you speak).
- Whisper local is essential for: enterprise privacy, offline demos, zero marginal cost at scale.
- The architecture must support both via a common `STTProvider` interface.

**Current state:** Using Deepgram Nova-2 (batch HTTP, not streaming). First upgrade: Nova-3 with WebSocket streaming.

---

## Layer 3: Language Model (LLM) — Meta-Prompting Engine

### What it does
The brain. Takes raw transcript + context and generates a structured, high-quality mega-prompt using the CO-STAR framework. This is a **two-step LangGraph pipeline**: Intent Analysis → Prompt Architecture.

### Comparative Analysis

| Model | TTFT | $/1M in | $/1M out | Meta-Prompt Quality | Local | Notes |
|-------|------|---------|----------|-------------------|-------|-------|
| **GPT-4o-mini** | 150-250ms | $0.15 | $0.60 | 91/100 | ❌ | Best speed/cost ratio |
| **GPT-5.4-mini** | 120-200ms | $0.12 | $0.48 | 94/100 | ❌ | Latest gen, fastest |
| GPT-4o | 300-450ms | $2.50 | $10.00 | 98/100 | ❌ | Overkill for meta-prompting |
| **Claude 3.5/3.7 Sonnet** | 350-500ms | $3.00 | $15.00 | 99/100 | ❌ | Best structured output quality |
| Claude Opus | 800-1500ms | $15.00 | $75.00 | 100/100 | ❌ | Too slow and expensive |
| **Qwen 2.5/3 (14B-32B)** | 15-30ms/tok | **$0.00** | **$0.00** | 88-96/100 | ✅ | Best local quality |
| Llama 3.3 (8B) | 15-35ms/tok | **$0.00** | **$0.00** | 86/100 | ✅ | Fastest local, lower quality |
| Llama 3.3/4 (70B) | 15-35ms/tok | **$0.00** | **$0.00** | 95/100 | ✅ 64GB+ | Near-GPT-4o quality |
| Gemma 2/3 (9B) | 20-40ms/tok | **$0.00** | **$0.00** | 84/100 | ✅ 8GB | Smallest viable local |
| *gpt-4-turbo-preview* *(current)* | *500-800ms* | *$10.00* | *$30.00* | *95/100* | ❌ | **⚠️ Deprecated model** |

### Verdict: **GPT-4o-mini (cloud) + Qwen 2.5 32B (local)**

#### Cloud Mode: GPT-4o-mini → GPT-5.4-mini

| ✅ Pros | ❌ Cons |
|---------|---------|
| <200ms TTFT — enables real-time feel | Requires API key + internet |
| $0.15/1M tokens — ~$0.001 per prompt | Cannot run locally |
| 91-94/100 on structured meta-prompting | Not the absolute best at CO-STAR (Claude is) |
| Native tool calling & JSON mode | Vendor lock-in risk |
| Streaming support for token-by-token UI | |

#### Local Mode: Qwen 2.5/3 (14B or 32B Instruct)

| ✅ Pros | ❌ Cons |
|---------|---------|
| $0.00 cost — unlimited prompts | 14B needs 10GB VRAM, 32B needs 20GB |
| 88-96/100 meta-prompting quality | Slower than cloud (~2-4s full response) |
| Runs on Mac M-series via llama.cpp/MLX | First load downloads ~10-20GB weights |
| 100% private — code never leaves machine | Lower quality than GPT-4o on edge cases |
| Multilingual (strong in ES, ZH, EN) | Requires manual quantization tuning |

**Why not Claude Sonnet?** It scores highest on structured prompt generation (99/100), but at $3/$15 per 1M tokens it's 20x more expensive than GPT-4o-mini. Reserve Claude for a future "Premium Quality" tier, not the default path.

**Why not keep gpt-4-turbo-preview?** It's deprecated, 3-5x slower, and 67x more expensive than GPT-4o-mini. Switching is a zero-risk, pure win.

**Current state:** Using `gpt-4-turbo-preview` (deprecated). Immediate action: switch to `gpt-4o-mini`.

---

## Layer 4: Text-to-Speech (TTS)

### What it does
Converts the LLM's text response to spoken audio. Not in the current MVP, but planned for the "Interactive Architect" mode (Mes 7-8 in roadmap) where the agent asks clarifying questions by voice.

### Comparative Analysis

| Provider | Quality (MOS) | TTFA | Cost | Voice Cloning | Local |
|----------|--------------|------|------|---------------|-------|
| **ElevenLabs Flash v2.5** | 4.8/5 | **75-120ms** | $0.015/1k chars | ✅ Instant (3s sample) | ❌ |
| ElevenLabs Turbo v2.5 | 4.9/5 | 200-300ms | $0.030/1k chars | ✅ Professional | Enterprise |
| OpenAI TTS (`tts-1`) | 4.5/5 | 300-500ms | $15/1M chars | ❌ (6 presets) | ❌ |
| **Kokoro-82M** | **4.6/5** | **<50ms (CPU!)** | **$0.00** | Basic preset voices | ✅ 300MB |
| **Qwen3-TTS** | 4.7/5 | 150-300ms | **$0.00** | ✅ Zero-shot cloning | ✅ GPU 8GB+ |
| ChatTTS | 4.5/5 | 200-400ms | **$0.00** | ✅ Emotion control | ✅ GPU 8GB+ |
| Coqui XTTS-v2 | 4.3/5 | 250-400ms | **$0.00** | ✅ 6-sec cloning | ✅ GPU |

### Verdict: **Kokoro-82M (local default) + ElevenLabs Flash (cloud premium)**

#### Local Default: Kokoro-82M

| ✅ Pros | ❌ Cons |
|---------|---------|
| **<50ms on CPU** — faster than any cloud API | English-focused (multilingual limited) |
| Only 82M params / 300MB — runs anywhere | No zero-shot voice cloning |
| 4.6/5 MOS rivals commercial engines | Fewer voice presets than ElevenLabs |
| ONNX runtime — no GPU required | |
| $0.00 cost, MIT license | |

#### Cloud Premium: ElevenLabs Flash v2.5

| ✅ Pros | ❌ Cons |
|---------|---------|
| Best voice quality in the industry (4.8/5) | $0.015/1k chars adds up at scale |
| 75ms TTFA — true conversational speed | Cloud dependency |
| Instant voice cloning from 3-sec sample | |
| Multilingual with accent preservation | |

**Why not OpenAI TTS?** Higher latency (300-500ms), lower quality (4.5/5), highest cost ($15/1M chars), and no voice cloning. It's inferior on every axis.

**Why not Qwen3-TTS?** Excellent quality (4.7/5) with zero-shot cloning, but requires GPU. Kokoro wins for the default because it runs on CPU at <50ms. Qwen3-TTS is the upgrade path when GPU is available.

**Current state:** No TTS implemented. Not needed until Interactive Mode (roadmap Mes 7-8).

---

## Layer 5: Transport Protocol

### What it does
How audio data moves between the client (macOS Swift app) and the backend (Python).

### Comparative Analysis

| Protocol | Latency | Browser | Complexity | Firewall | Best for |
|----------|---------|---------|------------|----------|----------|
| **WebSocket (WSS)** | **150-300ms** | ✅ 100% | **Low-Medium** | ✅ 99.9% pass | Desktop/mobile client apps |
| WebRTC (SRTP/UDP) | 50-120ms | ✅ Native | **High** (STUN/TURN) | Good (ICE fallback) | Multi-participant real-time |
| gRPC Streaming | 100-200ms | ⚠️ Proxy needed | Medium-High | Good | Backend-to-backend |
| **HTTP Multipart** *(current)* | **1000-3000ms** | ✅ 100% | **Lowest** | ✅ 100% | **⚠️ Non-real-time only** |

### Verdict: **WebSocket (WSS) for client↔backend**

| ✅ Pros | ❌ Cons |
|---------|---------|
| Full-duplex — audio up + transcripts down simultaneously | Slightly higher latency than WebRTC |
| Trivial to implement in Swift (URLSessionWebSocketTask) | Requires persistent connection management |
| No STUN/TURN infrastructure needed | TCP head-of-line blocking (minor for audio chunks) |
| Passes all corporate firewalls on port 443 | |
| Compatible with OpenAI Realtime protocol (S2S) | |
| FastAPI has native WebSocket support | |

**Why not keep HTTP Multipart?** Our current approach records a complete file, then uploads it as a single HTTP POST. This adds 1-3 seconds of inherent latency (recording must finish before upload starts). WebSocket allows streaming chunks as the user speaks — reducing perceived latency to near-zero.

**Why not WebRTC?** It's faster (50-120ms) but requires STUN/TURN server infrastructure. For a desktop native app talking to its own backend, WebSocket's simplicity at 150-300ms is the right tradeoff. WebRTC makes sense if we add browser-based or multi-participant features later.

**Current state:** HTTP multipart upload. Migration to WebSocket is the single highest-impact latency improvement.

---

## Layer 6: Voice Pipeline Framework

### What it does
Orchestrates the full VAD→STT→LLM→TTS pipeline, managing threading, queues, turn-taking, and interruption handling.

### Comparative Analysis

| Framework | Architecture | Overhead | Flexibility | Integration | Production |
|-----------|-------------|----------|-------------|-------------|-----------|
| **Pipecat** (Daily.co) | Frame-based DAG | <10ms | **Highest** | High (Python/async) | ✅ Production |
| **LiveKit Agents** | WebRTC Worker Pool | <15ms | High | High (Py/Node/Go) | ✅ Battle-tested |
| HF Speech-to-Speech | Thread+Queue Pipeline | <5ms | Medium | Medium | ✅ In production |
| Daily Bots / RTVI | Transport-integrated | <15ms | Medium | Very High (SDKs) | ✅ Production |
| Vocode | Telephony-focused | 20-40ms | Medium | High for telephony | ✅ Call centers |
| **Custom** *(current)* | FastAPI + REST | ~0ms | Unlimited | Low | ⚠️ Fragile |

### Verdict: **Start Custom (current), evaluate Pipecat at Step 2**

| Approach | ✅ Pros | ❌ Cons |
|----------|---------|---------|
| **Custom (current FastAPI)** | Zero framework overhead; full control; no new dependencies | Must implement turn-taking, buffering, interruption manually |
| **Pipecat** | Best granularity for prompt transformation pipelines; Daily.co backing; modular providers | New dependency; learning curve; Python-only |
| **HF Speech-to-Speech** | Ready-made pipeline; OpenAI Realtime compatible; Apple Silicon | Less control over intermediate text (harder to inspect/transform prompts) |

**Rationale:** For PromptVoice, we need to **intercept and transform the text between STT and LLM** (that's our entire product — meta-prompting). End-to-end pipelines like HF S2S make this harder because they optimize for pass-through. A custom or Pipecat-based approach lets us insert our LangGraph agent between STT output and final response.

**Migration path:**
1. **Now (Step 0-1):** Keep custom FastAPI, add WebSocket transport
2. **Step 2:** Evaluate Pipecat for frame-based pipeline management if complexity grows
3. **Step 3+:** If adding WebRTC multi-participant or browser client, adopt LiveKit Agents

---

## Layer 7: Infrastructure & Data

### Database: PostgreSQL 15

| ✅ Pros | ❌ Cons |
|---------|---------|
| Schema already defined in `init-db.sql` | Currently connected but unused (no data written) |
| JSONB for flexible agent state | Requires Docker for local dev |
| UUID primary keys ready | |
| Scales to millions of prompts | |

**Status:** Schema exists. Backend connects. No application code writes to it. **Step 0 priority.**

### Cache: Redis 7

| ✅ Pros | ❌ Cons |
|---------|---------|
| Sub-millisecond prompt cache lookups | Currently only used for health check ping |
| Pub/Sub for future agent event bus | |
| Session memory for future interactive mode | |

**Status:** Running but dormant. Activate for prompt caching at Step 1.

### Orchestration: Docker Compose

| ✅ Pros | ❌ Cons |
|---------|---------|
| Single `docker-compose up` starts everything | No auto-scaling |
| Reproducible dev environment | Analytics agent container references empty code |
| Health checks configured | |

**Status:** Functional for development. Production migration to K8s at Mes 6+.

---

## Latency Budget

### Current State (broken pipeline, theoretical)

| Step | Component | Actual | Target |
|------|-----------|--------|--------|
| Audio capture | AVAudioRecorder → file | ~0ms (async) | — |
| File upload | HTTP multipart POST | **1000-3000ms** ⛔ | <50ms (WebSocket) |
| STT | Deepgram Nova-2 (batch) | **1000-2000ms** | <250ms (Nova-3 stream) |
| LLM (Node 1) | gpt-4-turbo-preview | **2000-3000ms** | <200ms (gpt-4o-mini) |
| LLM (Node 2) | gpt-4-turbo-preview | **2000-3000ms** | <200ms (gpt-4o-mini) |
| Response render | JSON → UI | ~50ms | <50ms |
| **Total** | | **~6-11 seconds** ⛔ | **<750ms** ✅ |

### Target Architecture (after Step 2)

| Step | Component | Latency | Cumulative |
|------|-----------|---------|------------|
| VAD detects end of speech | Silero VAD (local) | <10ms | 10ms |
| Last audio chunk → backend | WebSocket | <50ms | 60ms |
| STT final transcript | Deepgram Nova-3 (streaming) | <250ms | 310ms |
| Context reading (parallel) | AXUIElement API | <100ms | — (parallel) |
| LLM TTFT (streaming) | GPT-4o-mini (streaming) | <200ms | 510ms |
| First tokens render in UI | SSE/WebSocket | <50ms | 560ms |
| Full prompt rendered | LLM streaming complete | +200-400ms | **<960ms** |

**From 6-11 seconds to under 1 second.** Not by magic — by choosing the right tools at each layer.

---

## Decision Log

| Date | Decision | Rationale |
|------|----------|-----------|
| Nov 2025 | Deepgram Nova-2 for STT | Best streaming API at the time, auto-language detect |
| Nov 2025 | gpt-4-turbo-preview for LLM | Best reasoning model available |
| Nov 2025 | HTTP multipart for transport | Simplest implementation for MVP |
| Nov 2025 | LangGraph for orchestration | Multi-step agent with clear node separation |
| **Aug 2026** | **Upgrade to gpt-4o-mini** | **67x cheaper, 3x faster, deprecated model swap** |
| **Aug 2026** | **Migrate to WebSocket transport** | **Eliminates 1-3s file upload latency** |
| **Aug 2026** | **Add Whisper local as offline STT** | **$0 cost, privacy, Apple Silicon optimized** |
| **Aug 2026** | **Select Kokoro-82M for future TTS** | **<50ms on CPU, 300MB, MIT license** |
| **Aug 2026** | **Evaluate Pipecat for pipeline v2** | **Best frame-level control for meta-prompting insertion** |
| **Sep 2026** | **Vendor 3 utility files from Pyanov/frog (MIT) into a new `macos-client/PromptVoiceAgent/` SwiftPM package** — `HotkeyMonitor.swift` (global fn hold-to-talk), `Paster.swift` (types/pastes into the focused app via Accessibility), `Permissions.swift` | Confirmed self-contained (AppKit/Carbon/AVFoundation only, no coupling to Frog's pet UI) by reading them in full. This is the "omnipresent" piece the roadmap's Context Manager assumed but never had: capture voice from any app, inject the optimized prompt back into it |
| **Sep 2026** | **Own SwiftPM package instead of forking Frog's build** | Frog's `Package.swift` requires Swift tools 6.2; this Mac's active toolchain (Xcode Command Line Tools) is 6.1, only fixable via `sudo xcode-select -s /Applications/Xcode.app`. A dependency-free package (no FluidAudio/LLM.swift) needs no such fix — `swift-tools-version: 5.9` builds clean today |
| **Sep 2026** | **STT/LLM stay cloud (Deepgram + GPT-4o-mini→gpt-4-turbo-preview, unchanged) for the voice-only MVP, not Frog's on-device SpeechAnalyzer/Parakeet + local Gemma** | Scope for this phase is activation-only (hotkey → existing `/process-audio` → `/improve-prompt` → paste); avoids the Speech Recognition permission entirely. On-device swap is a later, separate decision — this Mac (M4, 16GB) would only fit Frog's smallest local-LLM tier (Gemma E4B, ~5GB) |
| **Sep 2026** | **Documented the philosophical grounding of the Analyst/Architect intent model** ([docs/intent-philosophy.md](./docs/intent-philosophy.md)) — a scholastic frame (*obiectum actus* / *finis operantis*) for why complexity-tiered scaffolding is the right proportion, and why the system deliberately does not build a clarification-question loop | The single-touch (hold fn, speak once, paste) interaction is the product; a dialogue loop would trade that away. "Bidirectional interpretive transparency" is recorded there as a future, not-yet-built direction instead |

---

## Environment Variables

```bash
# Required
DEEPGRAM_API_KEY=           # STT cloud provider
OPENAI_API_KEY=             # LLM cloud provider
DB_PASSWORD=                # PostgreSQL password
REDIS_PASSWORD=             # Redis password

# Optional (future)
ELEVENLABS_API_KEY=         # TTS cloud premium
HF_TOKEN=                   # Gated model access (Llama, etc.)

# Infrastructure
DATABASE_URL=postgresql://oratorium:${DB_PASSWORD}@postgres:5432/oratorium
REDIS_URL=redis://:${REDIS_PASSWORD}@redis:6379/0
API_PORT=8000
ENVIRONMENT=development

# Limits
FREE_TIER_WORDS_WEEK=2000
MAX_AUDIO_DURATION_SEC=120
```

---

*This document is the source of truth for technology decisions. Every choice has a "why" and a migration path. Update it when decisions change.*
