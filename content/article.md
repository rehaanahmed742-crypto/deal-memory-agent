# I Stopped Re-reading CRM Notes Thanks to Hindsight

My sales agent answered a pricing question perfectly — using an email from three weeks earlier that nobody on the team had opened since it arrived. That is the whole pitch for DealMemory, and it is also the moment I stopped believing a stateless chatbot could do a sales job.

## The problem is not intelligence, it is forgetting

A modern LLM is a good reasoner with no past. Ask it about a deal and it will give you brisk, plausible, generic advice: check the budget, confirm the stakeholders, mind the timeline. All true. None of it closes anything, because the thing that actually decides a deal — *which* stakeholder, *what* budget ceiling, *which* incumbent just renewed at a discount — lived in a call three weeks ago and evaporated when the conversation ended.

Sales work is unusually memory-shaped. A deal is a slow accumulation of small facts: an objection raised on a discovery call, a CFO's approval limit mentioned almost as an aside, a competitor's name dropped twice, a security review that has to pass before anyone will look at a pilot. Reps re-read CRM notes before every call because the knowledge exists but is not reachable at the moment of use. I wanted an agent for whom recall was the default, not a homework assignment.

## What the system does

DealMemory is a FastAPI service with a small dashboard. The pipeline on the left lists deals — Acme Retail Group, Northwind Logistics, FinEdge Insurance. Logs of calls and email threads go into the timeline, and every interaction is retained into a dedicated memory bank for that deal. From there the agent does three things reps actually need before a call: answer questions about the deal, produce a pre-call brief, and draft a follow-up email. All three are composed from recalled facts.

The architectural decision that matters most is also the dullest: **one bank per deal**. Not one global memory with tags, not one ever-growing prompt. A bank per deal means recall is scoped by construction. When the agent answers a question about Acme, it cannot accidentally surface Northwind's budget, because that fact physically lives in a different bank. Scoping by storage beats scoping by prompt instructions, which are suggestions the model may or may not follow at 2 a.m. on a long context.

Under the hood I use [Hindsight](https://github.com/vectorize-io/hindsight) as the memory layer, following the [Hindsight documentation](https://hindsight.vectorize.io/) — retain on ingest, recall before answering. If you want the conceptual background first, Vectorize's page on [agent memory](https://vectorize.io/what-is-agent-memory) is a good ten minutes.

## Retain everything, recall before answering

The memory wrapper is deliberately boring. Every interaction — call notes, an email thread, a workshop summary — is split into facts and retained as it arrives:

```python
client.retain(bank_id="acme-retail", content="Priya Sharma objected that our "
              "quoted price is too high compared to incumbent LegacySuite.")
```

And before the agent says anything about a deal, it recalls from that deal's bank:

```python
results = client.recall(bank_id="acme-retail",
                        query="What is this deal's biggest pricing objection?")
for r in results.results:
    print(r.text)   # "LegacySuite renewed at a discount, so pricing is the main blocker."
```

Two rules fall out of this. First, retention happens at ingest time, while the text is in front of you, not later from someone's memory of the call — which is to say, from a paraphrase of a paraphrase. Second, generation happens *after* recall, from the recalled facts. The agent is never asked to "remember the context" from the conversation window. The conversation window is ephemeral by design; the bank is the durable part.

For local development the same retain/recall interface runs against a self-hosted mirror, and the UI badge always shows which mode is live. That sounds like a small thing until you are debugging at midnight: an agent that silently falls back to a different memory backend is an agent whose answers you cannot explain. Explicit modes, boring wrappers, no magic.

## The comparison that sold me

The feature I keep showing people is a comparison panel: one question, answered twice. Memory on, the answer cites the remembered objection. Memory off, the facts are simply not injected, and the answer collapses into generic sales advice.

```
WITH memory:    "Priya replied that LegacySuite renewed at a discount,
                 so pricing is the main blocker."
WITHOUT memory: "Without any remembered context for this specific deal,
                 I can only give generic advice: check budget,
                 stakeholders, timeline, incumbent tools..."
```

Nothing about the model changed between those two answers. The prompt on the right is not dumber; it is amnesiac. Watching that panel flip a skeptic in about ten seconds taught me more than any architecture diagram: in sales workflows, specificity *is* the intelligence. A rep does not need a more eloquent paragraph about budgets. They need "CFO Marc must approve anything over $30,000" before they quote a number.

The endpoint is intentionally symmetric — the same code path, with the recall step present or absent:

```python
hits = memory.recall(deal_id, body.question)
return {"with_memory": {"answer": answer_with(body.question, hits, company),
                        "recalled": hits},
        "without_memory": {"answer": generic_answer(body.question),
                           "recalled": []}}
```

Notice what "without" has to work hard to do: *not* know things. In a real deployment you would never ship that toggle. You ship it in the dashboard because it makes the value of the memory layer legible to anyone watching, including future me, six months from now, wondering why I added a memory system at all.

## Briefs and follow-ups, or: where recall pays rent

Answering questions is the visible magic, but the daily value is in the boring outputs. The pre-call brief groups recalled facts into objections, stakeholders, competitive landscape, and timeline. For Acme that means Priya's pricing objection, CFO Marc's approval limit, Tom Becker's SOC2 concern, and the LegacySuite renewal — assembled from three interactions across three weeks, in seconds, before the rep dials.

The follow-up draft is the same trick pointed at writing. A follow-up that says "per our earlier discussion" is filler. A follow-up that names the actual objection — the discount renewal, the security review, the two-store pilot Priya preferred — reads like a person who was paying attention, because mechanically, it was: the facts were recalled, then drafted around.

## What I got wrong

I initially retained whole interaction transcripts as single blobs. Recall quality was mush — everything matched everything, because a 400-word call note matches any query about that deal. Splitting retention into sentence-level facts fixed the precision problem immediately. Granularity of what you retain matters as much as the retrieval itself.

The honest limitation: recall is only as good as what gets logged. If a rep has the real conversation in the hallway and types "good chat" into the notes field, no memory system on earth can recover the objection that was raised. The system makes logging valuable — you see your own facts come back in the brief — but it cannot make people log. That is a workflow problem wearing a technical costume, and I suspect every team that adopts memory-backed agents meets it in week one.

## Lessons I would reuse

**Scope memory by storage, not by prompt.** One bank per deal made cross-deal leakage a non-issue instead of a recurring bug.

**Retain at ingest, recall before generation.** If either step is optional, it will be skipped under deadline pressure, and the agent quietly becomes amnesiac again.

**Make memory inspectable.** The Memory Inspector panel — every retained fact, every retain/recall event with its bank and query — turned "trust the agent" into "check the agent." Reps adopted it faster because they could audit it.

**Demo by subtraction.** The memory-off answer is the most persuasive artifact in the product. If you cannot show what your system loses without its key component, you probably do not understand what the component buys you.

The model was never the bottleneck. Deals are won on week-three details. Now my agent remembers them — and so, five seconds before every call, do I.
