"""Deal Intelligence Agent — a sales agent whose memory is the product.

Every deal = one Hindsight bank. Call notes/ emails are RETAINED, questions
RECALL from that bank, briefs/follow-ups are composed from recalled facts.
Memory OFF answers generically (no facts injected) — the before/after demo.
Optional LLM (Groq, OpenAI-compatible) polishes answers when GROQ_API_KEY set.
"""
import os
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.memory import Memory
from app.seed import DEALS

ROOT = Path(__file__).resolve().parent.parent
memory = Memory()
app = FastAPI(title="Deal Memory Agent")

deals = {d["id"]: {k: v for k, v in d.items() if k != "interactions"} for d in DEALS}
interactions = {d["id"]: [{"kind": k, "when_label": w, "text": t} for k, w, t in d["interactions"]] for d in DEALS}

# Seed banks once (retain every seeded interaction on first run).
for d in DEALS:
    if not memory.list_facts(d["id"]):
        for kind, when, text in d["interactions"]:
            memory.retain(d["id"], text, context=kind, when_label=when)


def llm(system, user):
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if not key:
        return None
    try:
        # httpx + UA: Groq/Cloudflare rejects urllib's default user-agent with 403.
        r = httpx.post("https://api.groq.com/openai/v1/chat/completions",
                       headers={"Authorization": f"Bearer {key}",
                                "Content-Type": "application/json",
                                "User-Agent": "Mozilla/5.0"},
                       json={"model": os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b"),
                             "messages": [{"role": "system", "content": system},
                                          {"role": "user", "content": user}],
                             "temperature": 0.3}, timeout=25)
        if r.status_code != 200:
            return None  # fall back to extractive answer, never fail the demo
        return r.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        return None  # fall back to extractive answer, never fail the demo


def get_deal(deal_id):
    if deal_id not in deals:
        raise HTTPException(404, "deal not found")
    return deals[deal_id]


def answer_with(question, hits, company):
    facts = "\n".join(f"- {h['text']}" for h in hits)
    polished = llm("You answer sales questions ONLY from the provided remembered facts. Cite specifics, invent nothing.",
                   f"Deal: {company}\nRemembered facts:\n{facts}\nQuestion: {question}")
    if polished:
        return polished
    if not hits:
        return "I have no remembered interactions for this deal yet — ask me after a call is logged."
    lead = hits[0]["text"]
    return f"{lead} " + (f"Also remembered: {hits[1]['text']}" if len(hits) > 1 else "")


def generic_answer(question):
    polished = llm("You are a helpful sales assistant with NO context about any specific deal. Answer generically.",
                   question)
    if polished:
        return polished
    return ("Without any remembered context for this specific deal, I can only give generic advice: "
            "check budget, stakeholders, timeline, incumbent tools and known blockers in your CRM notes "
            "before the call, and tailor pricing to the customer's stated constraints.")


class AskIn(BaseModel):
    question: str
    use_memory: bool = True


class InteractionIn(BaseModel):
    kind: str = "Call notes"
    when_label: str = "Today"
    text: str


class DealIn(BaseModel):
    company: str
    contact: str
    role: str = ""
    value: int = 0
    stage: str = "Discovery"
    close: str = ""


@app.get("/api/health")
def health():
    return {"status": "ok", "memory_mode": memory.mode,
            "llm": "groq" if os.environ.get("GROQ_API_KEY") else "extractive (no GROQ_API_KEY)",
            "deals": len(deals)}


@app.get("/api/deals")
def list_deals():
    return [{**d, "memories": len(memory.list_facts(d["id"])),
             "interactions_count": len(interactions[d["id"]])} for d in deals.values()]


@app.post("/api/deals")
def create_deal(body: DealIn):
    slug = "-" .join(body.company.lower().split()) or "deal"
    deal_id = slug if slug not in deals else f"{slug}-{len(deals)}"
    deals[deal_id] = {"id": deal_id, "company": body.company, "contact": body.contact,
                      "role": body.role, "value": body.value, "stage": body.stage, "close": body.close}
    interactions[deal_id] = []
    return deals[deal_id]


@app.get("/api/deals/{deal_id}")
def deal_detail(deal_id: str):
    return {**get_deal(deal_id), "interactions": interactions[deal_id],
            "memories": memory.list_facts(deal_id), "events": memory.events(deal_id)[-20:]}


@app.post("/api/deals/{deal_id}/interactions")
def add_interaction(deal_id: str, body: InteractionIn):
    deal = get_deal(deal_id)
    if len(body.text.strip()) < 20:
        raise HTTPException(422, "interaction text too short to retain")
    facts = memory.retain(deal_id, body.text, context=body.kind, when_label=body.when_label)
    interactions[deal_id].append({"kind": body.kind, "when_label": body.when_label, "text": body.text})
    return {"deal": deal["company"], "retained_facts": facts, "count": len(facts)}


@app.post("/api/deals/{deal_id}/ask")
def ask(deal_id: str, body: AskIn):
    deal = get_deal(deal_id)
    if not body.use_memory:
        return {"answer": generic_answer(body.question), "recalled": [], "use_memory": False}
    hits = memory.recall(deal_id, body.question)
    return {"answer": answer_with(body.question, hits, deal["company"]), "recalled": hits, "use_memory": True}


@app.post("/api/deals/{deal_id}/compare")
def compare(deal_id: str, body: AskIn):
    deal = get_deal(deal_id)
    hits = memory.recall(deal_id, body.question)
    return {"with_memory": {"answer": answer_with(body.question, hits, deal["company"]), "recalled": hits},
            "without_memory": {"answer": generic_answer(body.question), "recalled": []}}


def bucket(facts, *words):
    return [f["text"] for f in facts if any(w in f["text"].lower() for w in words)]


@app.post("/api/deals/{deal_id}/brief")
def brief(deal_id: str):
    deal = get_deal(deal_id)
    facts = memory.list_facts(deal_id)
    hits = memory.recall(deal_id, "objections stakeholders competitors pricing next steps timeline budget", limit=20)
    objections = bucket(facts, "objected", "concern", "worried", "blocker", "too high")
    stakeholders = bucket(facts, "must approve", "sign-off", "champion", "vp ", "cfo", "director", "lead", "officer")
    competitors = bucket(facts, "competitor", "incumbent", "legacysuite", "claimcore", "shortlist")
    lines = [f"Pre-call brief — {deal['company']} ({deal['contact']}, {deal['role']})",
             f"Value ${deal['value']:,} · Stage: {deal['stage']} · Target close: {deal['close']}", "",
             "Objections remembered:"]
    lines += [f"• {t}" for t in objections] or ["• None recorded yet"]
    lines += ["", "Stakeholders:"]
    lines += [f"• {t}" for t in stakeholders] or ["• None recorded yet"]
    lines += ["", "Competitive landscape:"]
    lines += [f"• {t}" for t in competitors] or ["• None recorded yet"]
    lines += ["", "Full timeline from memory:"]
    lines += [f"• [{f.get('when_label') or f.get('context')}] {f['text']}" for f in hits]
    text = llm("Write a tight pre-call sales brief from these facts only.", "\n".join(lines)) or "\n".join(lines)
    return {"brief": text}


@app.post("/api/deals/{deal_id}/followup")
def followup(deal_id: str):
    deal = get_deal(deal_id)
    facts = memory.list_facts(deal_id)
    objections = bucket(facts, "objected", "blocker", "too high", "concern")
    obj = objections[0] if objections else "your open questions"
    draft = (f"Hi {deal['contact'].split()[0]},\n\n"
             f"Thanks for the time. Following up on what you raised — {obj[0].lower() + obj[1:] if obj else obj}\n"
             f"To address it directly, I'd propose we start with the two-store pilot we discussed, "
             f"with success criteria and pricing locked before any wider rollout.\n\n"
             f"Happy to walk through the numbers on our next call.\n\nBest regards")
    polished = llm("Polish this follow-up email lightly, keep all specifics.", draft)
    return {"draft": polished or draft}


@app.get("/api/deals/{deal_id}/memories")
def memories(deal_id: str):
    get_deal(deal_id)
    return {"memories": memory.list_facts(deal_id), "events": memory.events(deal_id)}


@app.get("/")
def index():
    return FileResponse(ROOT / "static" / "index.html")


app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
