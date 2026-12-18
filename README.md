# DealMemory — a sales agent that remembers every deal

Sales reps waste hours re-reading CRM notes before calls. DealMemory retains every
call, email and objection into a per-deal memory bank with
[Hindsight](https://github.com/vectorize-io/hindsight), then recalls it to answer
questions, write pre-call briefs, and draft follow-ups that reference what the
prospect actually said weeks ago. Turn memory off and the same agent goes generic —
the dashboard shows both answers side by side.

## How Hindsight memory is used
- One **bank per deal** (`bank_id` = deal slug, shown in the UI).
- Logging an interaction calls `client.retain(bank_id=..., content=...)`.
- Asking, briefing and follow-ups call `client.recall(bank_id=..., query=...)`;
  answers are composed only from recalled facts when memory is on.
- With `HINDSIGHT_API_URL` set, the real
  [`hindsight_client`](https://hindsight.vectorize.io/) talks to Hindsight Cloud
  (`https://api.hindsight.vectorize.io` + `HINDSIGHT_API_KEY`) or a local server
  (`http://localhost:8888`). Without it, a JSON-persisted local mirror with the
  same retain/recall interface runs the demo keyless — the header badge always
  shows which mode is live. Docs: https://hindsight.vectorize.io/
  Agent memory explainer: https://vectorize.io/what-is-agent-memory

## Architecture
```
Browser (static JS) ──► FastAPI (app/main.py) ──► Memory (app/memory.py)
                                                      ├─► Hindsight Cloud / local server (optional)
                                                      └─► local JSON mirror (fallback + inspector)
                                                └─► Groq LLM (optional, GROQ_API_KEY)
```

## Run it
```bash
uv venv .venv && uv pip install -r requirements.txt   # or pip install -r requirements.txt
cp .env.example .env   # optional: add HINDSIGHT_API_KEY / GROQ_API_KEY
.venv/bin/python -m uvicorn app.main:app --port 8000
# open http://localhost:8000
.venv/bin/python -m pytest tests/ -q   # 5 tests: recall ranking, before/after, retain→recall, brief, health
```
Reset demo data: stop the server, delete `data/state.json`, restart (seed deals re-retain).

## Demo script (60 seconds)
1. Acme Retail is selected. Ask *“What is this deal's biggest pricing objection?”* —
   the comparison panel already shows it: memory cites the LegacySuite renewal;
   memory-off gives generic advice.
2. Click **Pre-call brief** — stakeholders (Priya, CFO Marc, Tom Becker/SOC2) from three separate calls.
3. Log a new call (“CFO approved budget after SOC2 passed”) — watch facts appear in
   the Memory Inspector, then ask about budget approval.
4. Click **Follow-up email** — draft references the remembered pricing objection.

## Notes
- Also install **Band AI desktop** (https://www.band.ai) per event requirements.
- Optional LLM is Groq (`openai/gpt-oss-120b` default); without a key answers are
  extractive from recalled facts, so the demo never depends on a network call.
- ponytail ceiling: local fallback uses keyword ranking; Hindsight live mode replaces it with semantic retrieval.
