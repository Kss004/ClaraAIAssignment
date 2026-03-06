# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Clara Answers intern assignment: a zero-cost automation pipeline that converts demo/onboarding call recordings into Retell AI voice agent configurations for service trade businesses (fire protection, HVAC, sprinkler/alarm, electrical).

Pipeline: Recording → Whisper transcription → n8n workflow → Gemini extraction → Account Memo JSON → Retell Agent Spec → versioned outputs → Asana task

## Stack

- **Orchestrator**: n8n (self-hosted via Docker, port 5678)
- **LLM**: Gemini 2.5 Flash free tier for extraction (via HTTP Request node)
- **Fallback LLM**: Ollama (qwen3:4b) — documented alternative
- **Transcription**: faster-whisper (Python, run on host before n8n workflow)
- **Storage**: Local JSON files in `outputs/accounts/<account_id>/v1/` and `v2/`
- **Task tracker**: Asana free tier
- **Python**: 3.13, venv at `./venv` (used only for transcription scripts)

## Build & Run

```bash
# 1. Setup
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # Add GEMINI_API_KEY, ASANA_TOKEN

# 2. Start n8n
docker-compose up -d   # n8n at http://localhost:5678

# 3. Transcribe recordings (run on host, before n8n workflows)
cd scripts
python transcribe.py "../data/demo/<recording_folder>" --model base

# 4. Run Pipeline A in n8n UI (localhost:5678) → triggers demo→v1
# 5. Run Pipeline B in n8n UI → triggers onboarding→v2
```

## Architecture

### Pipeline A: Demo Call → v1 (n8n workflow)
Manual Trigger → List demo folders → Read transcript+chat → Gemini extract memo → Validate & generate account_id → Generate agent spec (template) → Save to `outputs/accounts/<id>/v1/`

### Pipeline B: Onboarding → v2 (n8n workflow)
Manual Trigger → List onboarding folders → Read transcript → Gemini extract updates → Load v1 memo → Patch (merge, don't overwrite) → Generate v2 spec → Save to `outputs/accounts/<id>/v2/` + `changes.json`

## Repository Structure

```
docker-compose.yml              # n8n container config
.env / .env.example             # API keys (GEMINI_API_KEY, ASANA_TOKEN)
scripts/
  transcribe.py                 # Whisper transcription CLI
  utils.py                      # Shared helpers (ID gen, chat parser, patching)
data/
  demo/<recording_folders>/     # Demo call Zoom recordings + transcript.txt
  onboarding/<recording_folders>/ # Onboarding recordings
outputs/
  accounts/<account_id>/
    v1/memo.json, agent_spec.json, status.json
    v2/memo.json, agent_spec.json, changes.json, status.json
workflows/
  pipeline_a.json               # n8n workflow export
  pipeline_b.json               # n8n workflow export
```

## Data Format

Zoom recording folders: `audio*.m4a`, `video*.mp4`, `chat.txt`, `recording.conf`.
Transcription produces `transcript.txt` in the same folder (idempotent, skips if exists).

## Key Schemas

**Account Memo JSON fields**: `account_id`, `company_name`, `business_hours`, `office_address`, `services_supported`, `emergency_definition`, `emergency_routing_rules`, `non_emergency_routing_rules`, `call_transfer_rules`, `integration_constraints`, `after_hours_flow_summary`, `office_hours_flow_summary`, `questions_or_unknowns`, `notes`

**Retell Agent Spec fields**: `agent_name`, `voice_style`, `system_prompt`, `begin_message`, `key_variables`, `tool_invocation_placeholders`, `call_transfer_protocol`, `fallback_protocol`, `version`

## Prompt Hygiene (Critical)

Generated system prompts must have two flows:

**Business hours**: greeting → ask purpose → collect name+number → route/transfer → fallback if transfer fails → confirm next steps → "anything else" → close

**After hours**: greeting → purpose → confirm emergency → if emergency: collect name+number+address, attempt transfer, fallback → if non-emergency: collect details, confirm follow-up → "anything else" → close

- Never mention "function calls" or tools to the caller
- Never hallucinate — flag missing data in `questions_or_unknowns`
- Only collect info needed for routing and dispatch

## Design Principles

- **Idempotent**: running twice produces same results
- **Patch, don't overwrite**: Pipeline B merges into v1, preserving unrelated fields
- **No hallucination**: missing info → `questions_or_unknowns`
- **v1 = only explicit demo data**, v2 = refined with onboarding
- **Flag conflicts** between demo and onboarding explicitly

## Docker Volumes (inside n8n container)

- `/home/node/scripts` → `./scripts` (read-only)
- `/home/node/data` → `./data`
- `/home/node/outputs` → `./outputs`
- `/home/node/workflows` → `./workflows` (read-only)
