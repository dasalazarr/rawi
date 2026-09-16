# Security Policy

PromptVoice Architect is early-stage software. Please read this before reporting an issue.

## Reporting a vulnerability

**Do not open a public GitHub issue for security vulnerabilities.**

Instead, use GitHub's private reporting: go to the **Security** tab of this repository → **Report a vulnerability**. This opens a private advisory visible only to the maintainer until it's resolved.

If you can't use that flow, contact **@dasalazarr** on GitHub directly.

Please include: what you found, steps to reproduce, and the potential impact. We'll acknowledge reports as soon as we can — this is a small early-stage project without a dedicated security team, so response times won't match a funded company's SLA.

## Scope and known sensitive surfaces

Worth knowing if you're auditing this project:

- **API keys** (Deepgram, DeepSeek, OpenAI) are read from environment variables (`.env`, never committed — see `.env.example` for the required names) and passed to `backend/`. They are not persisted anywhere else.
- **`macos-client/PromptVoiceAgent`** requests macOS Microphone and Accessibility permissions. Accessibility is used to type/paste the generated prompt into whichever app is focused (`Paster.swift`) and to run a global hotkey listener (`HotkeyMonitor.swift`) — both adapted from [Pyanov/frog](https://github.com/Pyanov/frog) (MIT), see that directory's `THIRD_PARTY_LICENSES.md`. Audio recorded while the hotkey is held is written to a temp file, uploaded to your own backend for transcription, and deleted immediately after.
- The backend has no authentication on its endpoints yet (`/process-audio`, `/improve-prompt`, `/analyze-speech`) — it's designed to run on `localhost` for a single local user, not as an exposed service. Do not deploy it publicly without adding auth first.

## Supported versions

Pre-1.0, single evolving branch — only the latest `main` is supported. There are no maintained older versions.
