# Repository Guidelines

## Project Structure & Module Organization
- `server/` – FastAPI backend (`server/main.py`) with `/generate-song`, `/generate-song-audio`, and `/health`. Loads `.env`, handles CORS, calls OpenAI for prompt generation and ElevenLabs for audio.
- `scripts/` – Developer utilities:
  - `scripts/call_generate_song.py` – sends photos + description to the API, saves prompt and MP3 to `outputs/`.
  - `scripts/test_compose.py` – direct ElevenLabs compose sanity check.
- `outputs/` – Local dev artifacts: `outputs/prompts/` and `outputs/songs/` (do not commit large binaries).
- `.env.example` – Required env keys and defaults. Copy to `.env`.
- `README.md` – Setup, configuration, and usage.

## Build, Test, and Development Commands
- Create venv + install: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
- Run API locally: `uvicorn server.main:app --reload`
- Quick end‑to‑end test (30–180s):
  - `python scripts/call_generate_song.py --desc "My day..." --duration 30 path/to/photo1.jpg path/to/photo2.jpg`
- cURL stream example: `curl -X POST http://localhost:8000/generate-song-audio -F "description=test" -F "duration_seconds=30" -o song.mp3`

## Coding Style & Naming Conventions
- Python 3.9+, 4‑space indentation, type hints where practical.
- Names: `snake_case` for functions/variables, `PascalCase` for classes, lowercase module/dir names.
- Keep endpoints small and focused; isolate external calls in helpers; avoid unnecessary abstractions.
- Update `README.md` when changing env vars or endpoints.

## Testing Guidelines
- This repo uses pragmatic, script‑based testing:
  - Use `scripts/call_generate_song.py` to verify prompt quality and audio output.
  - Prefer short (30–60s) clips during iteration; use 180s for final checks.
- If adding logic to prompt building, consider adding lightweight unit tests later with `pytest` (not required yet).

## Commit & Pull Request Guidelines
- Commits: imperative mood, concise scope (e.g., "Add streaming endpoint and CORS").
- PRs: include summary, reproduction steps/commands, env var changes, and sample prompt output. Avoid committing large MP3s; link to artifacts if needed.

## Security & Configuration Tips
- Never commit `.env` or API keys. Configure `OPENAI_*`, `ELEVENLABS_*`, `CORS_ORIGINS`, and `DEFAULT_STYLE_PROMPT` via environment (Railway/host).
- CORS: restrict in production to expected client origins.

## Agent-Specific Instructions
- Use minimal, surgical changes consistent with the existing style. Prefer `apply_patch`. Don’t introduce new frameworks without discussion. Keep responses and docs concise and actionable.
