# Contributing to PromptVoice Architect

Thanks for considering a contribution. This is an early-stage project — expect rough edges.

## Development setup

**Backend (Python):**
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Or via Docker (full stack — Postgres, Redis, API): `docker-compose up -d` from the repo root. Copy `.env.example` to `.env` first and fill in your own API keys (Deepgram, DeepSeek); never commit `.env`.

**macOS client:**
```bash
cd macos-client/PromptVoiceAgent
./build.sh
open build/PromptVoiceAgent.app
```
SwiftPM only, no Xcode project needed. See that directory's own notes for permissions (Microphone, Accessibility) the app requests on first launch.

## Running tests

```bash
cd backend
python -m unittest discover -s tests -v
```

Note: `tests/test_complexity_tiering.py` calls the real LLM and is skipped automatically unless `DEEPSEEK_API_KEY` is set in your environment.

## Making changes

- Open an issue before a large change (new feature, architecture shift) so we can align on approach first. Small fixes can go straight to a PR.
- Keep PRs focused — one logical change per PR.
- If you touch `backend/agent/prompts.py`, run the tests above; that file drives the whole meta-prompting behavior and has regression tests specifically to catch prompt drift.
- Match the existing code style in the file you're editing rather than introducing a new convention.

## Reporting bugs

Open a GitHub issue with: what you did, what you expected, what happened instead, and your OS/Python/Swift version if relevant.

For security issues, see [SECURITY.md](./SECURITY.md) instead of opening a public issue.
