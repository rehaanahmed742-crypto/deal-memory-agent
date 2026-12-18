"""Memory layer.

Real path: Hindsight (Vectorize) via `hindsight_client.Hindsight`
  client.retain(bank_id=..., content=...)
  client.recall(bank_id=..., query=...) -> .results[].text
  client.reflect(bank_id=..., query=...) -> .text
Activated when HINDSIGHT_API_URL is set (cloud: https://api.hindsight.vectorize.io
with HINDSIGHT_API_KEY, or local server http://localhost:8888).

Fallback: LocalMemory, a JSON-persisted keyword-ranked mirror with the same
retain/recall interface, so the demo runs with no keys. The UI labels which
mode is live. ponytail: keyword ranking, swap for embeddings if hits get noisy.
"""
import json, os, re, uuid
from datetime import datetime, timezone
from pathlib import Path

STOP = set("what was were is are the a an did does do tell me about for of this that their they it its on in to and or".split())
STATE_FILE = Path(os.environ.get("MEMORY_FILE", Path(__file__).resolve().parent.parent / "data" / "state.json"))


def _keywords(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and len(w) > 2]


class LocalMemory:
    def __init__(self, path=STATE_FILE):
        self.path = Path(path)
        self.state = {"banks": {}, "events": []}
        if self.path.exists():
            try:
                self.state = json.loads(self.path.read_text())
            except Exception:
                pass

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state, indent=1))
        tmp.replace(self.path)

    def retain(self, bank_id, content, context="", when_label=""):
        facts = []
        for sentence in re.split(r"(?<=[.!?])\s+", content.strip()):
            sentence = sentence.strip()
            if len(sentence) < 15:
                continue
            fact = {"id": uuid.uuid4().hex[:8], "text": sentence, "context": context,
                    "when_label": when_label, "bank_id": bank_id,
                    "ts": datetime.now(timezone.utc).isoformat()}
            self.state["banks"].setdefault(bank_id, []).append(fact)
            facts.append(fact)
        if facts:
            self.state["events"].append({"type": "retain", "bank_id": bank_id,
                "query": content[:120], "hits": len(facts), "ts": datetime.now(timezone.utc).isoformat()})
            self._save()
        return facts

    def recall(self, bank_id, query, limit=6):
        words = set(_keywords(query))
        scored = []
        for fact in self.state["banks"].get(bank_id, []):
            score = sum(1 for w in words if w in fact["text"].lower())
            scored.append((score, fact))
        scored.sort(key=lambda x: -x[0])
        hits = [f for s, f in scored[:limit] if s > 0] or [f for _, f in scored[:limit]]
        self.state["events"].append({"type": "recall", "bank_id": bank_id,
            "query": query, "hits": len(hits), "ts": datetime.now(timezone.utc).isoformat()})
        self._save()
        return hits

    def list_facts(self, bank_id):
        return self.state["banks"].get(bank_id, [])

    def events(self, bank_id=None):
        ev = self.state["events"]
        return [e for e in ev if e["bank_id"] == bank_id] if bank_id else ev


class Memory:
    """Hindsight when configured, LocalMemory otherwise (and on any live error)."""
    def __init__(self):
        self.local = LocalMemory()
        self.client = None
        self.mode = "local-fallback"
        url = os.environ.get("HINDSIGHT_API_URL", "").strip()
        if url:
            try:
                from hindsight_client import Hindsight
                kwargs = {"base_url": url}
                if os.environ.get("HINDSIGHT_API_KEY"):
                    kwargs["api_key"] = os.environ["HINDSIGHT_API_KEY"]
                self.client = Hindsight(**kwargs)
                self.mode = "hindsight-live"
            except Exception:
                self.client, self.mode = None, "local-fallback"

    def retain(self, bank_id, content, context="", when_label=""):
        facts = self.local.retain(bank_id, content, context, when_label)  # inspector mirror
        if self.client:
            try:
                self.client.retain(bank_id=bank_id, content=content)
            except Exception:
                self.mode = "local-fallback (hindsight unreachable)"
        return facts

    def recall(self, bank_id, query, limit=6):
        if self.client:
            try:
                res = self.client.recall(bank_id=bank_id, query=query)
                hits = [{"text": r.text, "source": "hindsight"} for r in getattr(res, "results", [])]
                if hits:
                    return hits[:limit]
            except Exception:
                self.mode = "local-fallback (hindsight unreachable)"
        return [{**f, "source": "local-mirror"} for f in self.local.recall(bank_id, query, limit)]

    def list_facts(self, bank_id):
        return self.local.list_facts(bank_id)

    def events(self, bank_id=None):
        return self.local.events(bank_id)
