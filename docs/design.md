# Design — Deal Memory Agent (auto-approved: user asked to execute the guide end-to-end)

**Intent:** Sales reps waste hours re-reading CRM notes before calls. This agent retains every
interaction per deal into its own memory bank and recalls it to brief the rep and draft follow-ups.
Memory is the product (25% judging criterion), so the UI makes it visible: Memory Inspector,
retain/recall event log, and a WITH vs WITHOUT memory comparison for the same question.

**Approach chosen:** FastAPI + vanilla HTML/CSS/JS (no build step).
Rejected: React/Vite SPA (build/toolchain cost, no demo benefit); single-file script (not full-stack,
no API to show retain/recall calls in terminal).

**Memory:** Real [Hindsight](https://github.com/vectorize-io/hindsight) client
(`hindsight_client.Hindsight`, `retain`/`recall`/`reflect`, one `bank_id` per deal) when
`HINDSIGHT_API_URL` is set; JSON-persisted local mirror with the same interface otherwise,
so judges can run it keyless and watch the mode badge flip when keys are added.

**LLM:** Optional Groq (OpenAI-compatible) polishes answers/briefs when `GROQ_API_KEY` is set;
extractive answers from recalled facts otherwise. Memory OFF never receives facts.

**Non-goals:** auth, multi-user CRM sync, embeddings (keyword ranking is the stated ceiling).
