# Progress Tracker — Clara AI Assignment

## Completed
- [x] Read and understood assignment requirements (PDFs)
- [x] Decided on stack: n8n (Docker) + Gemini 2.5 Flash + Whisper + Asana + local JSON
- [x] Created CLAUDE.md with project context
- [x] Created implementation plan
- [x] Step 1: Project scaffolding (.gitignore, requirements.txt, .env.example, directory structure)
- [x] Step 2: Docker setup (docker-compose.yml, n8n running at localhost:5678)
- [x] Step 3: scripts/transcribe.py — Whisper transcription working (tested with tiny model)
- [x] Step 4: scripts/utils.py — shared helpers (chat parser, ID gen, validation, patching)
- [x] Step 5: n8n Pipeline A workflow created and imported (demo → v1)
- [x] Step 6: n8n Pipeline B workflow created and imported (onboarding → v2)
- [x] Step 7: Gemini extraction prompt designed (in n8n Code nodes)
- [x] Step 8: Prompt generator (template-based, in n8n Code nodes)
- [x] Updated CLAUDE.md with actual architecture
- [x] .env configured with Gemini API key, Asana PAT, and Project ID
- [x] n8n owner account set up, both workflows visible in dashboard
- [x] Gemini API key verified working (curl test passed)
- [x] Pipeline A end-to-end SUCCESS — v1 outputs generated for Ben's Electric Solutions
- [x] Pipeline B end-to-end SUCCESS — v2 outputs with 15 field changes, all unknowns resolved
- [x] Synthetic onboarding transcript created for testing

## Issues Fixed
- n8n blocks `require('fs')` → fixed with `NODE_FUNCTION_ALLOW_BUILTIN=fs,path,crypto`
- n8n blocks `$env` and `process.env` access → fixed by reading API key from file (`scripts/.gemini_key`)
- n8n blocks `fetch()` → fixed by switching to n8n's built-in `$http.request()`

## In Progress
- [ ] Asana integration (add Asana node to workflows)

## Remaining
- [ ] Re-transcribe with `base` model for better quality (currently used `tiny`)
- [ ] README.md — architecture, setup, how to run, limitations
- [ ] Final workflow export verification
- [ ] Clean up docker-compose.yml (remove deprecated `version` field)

## Key Decisions Made
| Decision | Choice | Reason |
|----------|--------|--------|
| Orchestrator | n8n (Docker) | Assignment-preferred, visual workflow export |
| LLM | Gemini 2.5 Flash free tier | Zero-cost, high quality extraction |
| Fallback LLM | Ollama (qwen3:4b) | For reviewers without Gemini key |
| Transcription | faster-whisper (local) | Zero-cost, runs on CPU |
| Storage | Local JSON files | Simplest, version-controlled |
| Task tracker | Asana free tier | Assignment-suggested |
| API key handling | File-based (`scripts/.gemini_key`) | n8n blocks env var access in Code nodes |

## Data Available
- 1 Zoom recording (demo call for Ben's Electric Solutions):
  - `data/demo/2026-01-14 11.04.17 Clara Product_s Personal Meeting Room/`
  - audio1975518882.m4a (15MB, ~26 min), transcript.txt generated (tiny model)
  - chat.txt: G&M Pressure washing, Shelley Manley, 403-870-8494
- No onboarding recordings yet — pipeline handles N recordings when provided

## Files Created
- `docker-compose.yml` — n8n container with mounted volumes + builtin module access
- `.env.example` / `.env` — API keys configured
- `.gitignore` — excludes venv, recordings, .env, .gemini_key
- `requirements.txt` — faster-whisper, requests
- `scripts/transcribe.py` — Whisper CLI transcription tool
- `scripts/utils.py` — shared Python utilities
- `scripts/.gemini_key` — Gemini API key file (gitignored)
- `workflows/pipeline_a.json` — n8n Pipeline A (demo → v1)
- `workflows/pipeline_b.json` — n8n Pipeline B (onboarding → v2)

## Environment
- Python 3.13 venv at ./venv (faster-whisper + requests installed)
- Docker running, n8n container active at localhost:5678
- Gemini API key verified working
- Asana PAT and Project ID configured
- Ollama installed with: qwen3:4b, phi3.5, deepseek-coder-v2:16b, gpt-oss:20b, phi3

## Next Steps to Resume
1. Refresh n8n at localhost:5678, open Pipeline A, click Execute workflow
2. If successful, check `outputs/accounts/` for v1 outputs
3. Add Asana node to workflows
4. Test Pipeline B with synthetic onboarding data
5. Write README.md
