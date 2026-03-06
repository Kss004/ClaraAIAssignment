# Clara Answers — Zero-Cost Automation Pipeline

Demo Call Recording → Retell Agent Draft → Onboarding Updates → Agent Revision

An automation pipeline that converts messy, real-world sales and onboarding conversations into deployable AI voice agent configurations for service trade businesses (electrical, HVAC, fire protection, sprinkler/alarm).

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Pipeline A (Demo → v1)                   │
│                                                                 │
│  Manual Trigger                                                 │
│       → List demo folders in data/demo/                         │
│       → Read transcript.txt + chat.txt                          │
│       → Gemini 2.5 Flash: extract Account Memo JSON             │
│       → Validate & enrich memo, generate account_id             │
│       → Generate Retell Agent Spec (template-based prompt)      │
│       → Save to outputs/accounts/<id>/v1/                       │
│       → Create Asana task                                       │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                    Pipeline B (Onboarding → v2)                 │
│                                                                 │
│  Manual Trigger                                                 │
│       → List onboarding folders in data/onboarding/             │
│       → Read transcript.txt                                     │
│       → Gemini 2.5 Flash: extract onboarding updates            │
│       → Load v1 memo, patch (merge, don't overwrite)            │
│       → Generate v2 Agent Spec from merged memo                 │
│       → Save to outputs/accounts/<id>/v2/ + changes.json        │
│       → Update Asana task                                       │
└─────────────────────────────────────────────────────────────────┘
```

## Stack

| Component | Choice | Cost |
|-----------|--------|------|
| Orchestrator | n8n (self-hosted via Docker) | Free |
| LLM | Gemini 2.5 Flash (free tier API) | Free |
| Transcription | faster-whisper (local, CPU) | Free |
| Storage | Local JSON files | Free |
| Task Tracker | Asana (free tier, PAT) | Free |
| Fallback LLM | Ollama (qwen3:4b) | Free |

## Setup

### Prerequisites
- Docker and Docker Compose
- Python 3.10+ with pip
- A [Gemini API key](https://aistudio.google.com/apikey) (free, no credit card)
- An [Asana Personal Access Token](https://app.asana.com/0/developer-console) (free tier)

### 1. Clone and configure

```bash
git clone <repo-url>
cd ClaraAIAssignment

# Create Python venv and install dependencies
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Copy env template and fill in your keys
cp .env.example .env
# Edit .env with your GEMINI_API_KEY, ASANA_TOKEN, ASANA_PROJECT_ID
```

### 2. Create credential files for n8n

n8n's sandboxed Code nodes cannot access environment variables. API keys are read from files mounted into the container.

```bash
# Gemini API key (REQUIRED)
echo "your-gemini-api-key" > scripts/.gemini_key

# Asana credentials (REQUIRED for task tracking)
echo "your-asana-pat" > scripts/.asana_token
echo "your-asana-project-gid" > scripts/.asana_project_id
```

These files are in `.gitignore` and will never be committed.

### 3. Start n8n

```bash
docker-compose up -d
# n8n will be available at http://localhost:5678
```

On first launch, create an owner account when prompted.

### 4. Transcribe recordings (if needed)

If your recordings only have audio (no `transcript.txt`), transcribe them first:

```bash
source venv/bin/activate
cd scripts

# Transcribe a single recording folder
python transcribe.py "../data/demo/<recording_folder>" --model base

# Transcribe all demo recordings
for dir in ../data/demo/*/; do python transcribe.py "$dir" --model base; done

# Transcribe all onboarding recordings
for dir in ../data/onboarding/*/; do python transcribe.py "$dir" --model base; done
```

If transcripts are already provided, skip this step — the pipelines read `transcript.txt` directly.

### 5. Run the pipelines

1. Open http://localhost:5678
2. Open **Pipeline A — Demo Call to Agent v1** → click **Execute workflow**
3. Wait for completion (~25s per recording)
4. Open **Pipeline B — Onboarding to Agent v2** → click **Execute workflow**

Pipeline A must run before Pipeline B (B patches the v1 memo created by A).

## Input Data

Place recordings in the following structure:

```
data/
  demo/
    <recording_folder_1>/
      transcript.txt        # Required (or audio*.m4a to transcribe)
      chat.txt              # Optional (Zoom chat with contact info)
    <recording_folder_2>/
      ...
  onboarding/
    <recording_folder_1>/
      transcript.txt
    <recording_folder_2>/
      ...
```

Each pipeline processes **all folders** in its respective directory. Handles N recordings.

## Output Structure

```
outputs/accounts/<account_id>/
  v1/
    memo.json               # Extracted account memo from demo call
    agent_spec.json          # Retell agent config with system prompt
    status.json              # Pipeline execution metadata
  v2/
    memo.json               # Patched memo with onboarding data
    agent_spec.json          # Updated agent config
    changes.json             # Detailed changelog (field, old, new, action)
    status.json
```

### Account Memo Fields

`account_id`, `company_name`, `business_hours`, `office_address`, `services_supported`, `emergency_definition`, `emergency_routing_rules`, `non_emergency_routing_rules`, `call_transfer_rules`, `integration_constraints`, `after_hours_flow_summary`, `office_hours_flow_summary`, `questions_or_unknowns`, `notes`, `contact_info`, `pricing`, `special_customers`

### Retell Agent Spec Fields

`agent_name`, `voice_style`, `system_prompt`, `begin_message`, `key_variables`, `tool_invocation_placeholders`, `call_transfer_protocol`, `fallback_protocol`, `version`

The `system_prompt` includes both business-hours and after-hours call flows with greeting, purpose identification, name/number collection, routing, transfer fallback, and close.

## Design Principles

- **Zero hallucination**: missing info goes to `questions_or_unknowns`, never invented
- **Patch, don't overwrite**: Pipeline B merges into v1 — null onboarding fields don't regress v1 data
- **Version history**: v1 and v2 coexist, changes.json logs every field change with old/new values
- **Idempotent**: running pipelines twice produces consistent results
- **Batch-capable**: processes all recordings in a directory, not just one

## Prompt Discipline

Generated agent system prompts follow this structure:

**Business hours flow**: greeting → ask purpose → collect name + number → route/transfer → fallback if transfer fails → confirm next steps → "anything else?" → close

**After hours flow**: greeting → ask purpose → confirm emergency → emergency path (collect info, transfer, fallback) / non-emergency path (collect details, confirm follow-up) → "anything else?" → close

Rules enforced:
- Never mentions internal tools, functions, or systems to the caller
- Only collects info needed for routing and dispatch
- Pricing shared only when caller asks

## Versioning Logic (v1 → v2)

Pipeline B applies these merge rules:
- Onboarding data **overrides** demo data for the same field
- `null` onboarding fields **do not regress** v1 values
- All changes are logged in `changes.json` with `field`, `action` (filled/updated), `old`, `new`, `source`
- Resolved items are removed from `questions_or_unknowns`

## Key Technical Notes

- **n8n sandbox restrictions**: Code nodes run in an isolated task runner that blocks `fetch()`, `$http`, `process.env`, and `$env`. Workarounds:
  - API calls use Node.js native `require('https')` module
  - Credentials are read from files via `require('fs')`
  - Enabled via `NODE_FUNCTION_ALLOW_BUILTIN=fs,path,crypto,https` in docker-compose.yml
- **Gemini 2.5 Flash** is a thinking model that returns multi-part responses. The pipelines handle this with multi-part parsing and JSON sanitization for unescaped newlines.
- **Account ID** is a deterministic SHA256 hash of the lowercase company name (`acct_<hash[:12]>`). Pipeline B uses fuzzy matching to find v1 accounts even if Gemini extracts slightly different company names across runs.

## Fallback: Ollama (no API key needed)

If you don't have a Gemini API key, you can use Ollama as a local LLM:

```bash
# Install Ollama and pull a model
ollama pull qwen3:4b

# Update the Gemini nodes in n8n to point to Ollama instead
# Change the API URL to: http://host.docker.internal:11434/v1/chat/completions
# Use OpenAI-compatible format (Ollama supports this)
```

The docker-compose.yml already includes `OLLAMA_URL` and `OLLAMA_MODEL` environment variables for this purpose.

## Limitations

- Gemini free tier has rate limits (10 RPM, 250 RPD) — sufficient for 10 recordings but may need delays for larger batches
- Company name variations across Gemini runs can create duplicate account folders (mitigated by fuzzy matching in Pipeline B)
- Transcription quality depends on audio quality and Whisper model size (`tiny` is fast but less accurate; `base` or `small` recommended)
- Retell agent spec is a configuration JSON — actual deployment to Retell requires their API (not free-tier accessible, so spec is output as JSON)
