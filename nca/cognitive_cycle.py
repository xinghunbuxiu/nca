"""First bounded symbolic cognition loop: observe, parse, remember, infer, revise evidence, persist."""
from __future__ import annotations
from dataclasses import asdict
import json
from pathlib import Path
from .facts import Fact, FactMemory
from .inference import InferenceEngine

SCHEMA_VERSION = 1

class CognitiveCycle:
    def __init__(self, facts=(), events=()):
        self.memory = FactMemory(facts)
        self.events = [dict(event) for event in events]
        self._validate_events(self.events)

    @staticmethod
    def _validate_events(events):
        for event in events:
            if not isinstance(event, dict) or not isinstance(event.get("type"), str):
                raise ValueError("invalid cognitive event")
            if not isinstance(event.get("sequence"), int) or event["sequence"] < 1:
                raise ValueError("event sequence must be positive")

    def _record(self, kind, payload):
        self.events.append({"sequence": len(self.events) + 1, "type": kind, **payload})

    def observe(self, text, source="user"):
        if not isinstance(text, str) or not text.strip() or not isinstance(source, str) or not source.strip():
            raise ValueError("observation text and source must be non-empty strings")
        known = {fact.key() for fact in self.memory.facts}
        results = self.memory.ingest(text, source)
        parsed, rejected = [], []
        for result in results:
            if result.fact is None:
                item = {"status": result.status, "reason": result.reason, "source": source}
                rejected.append(item)
                self._record("OBSERVATION_NOT_LEARNED", item)
                continue
            fact = result.fact
            fresh = fact.key() not in known
            known.add(fact.key())
            item = {"subject": fact.subject, "relation": fact.relation, "object": fact.object,
                    "polarity": fact.polarity, "source": fact.source, "new": fresh}
            parsed.append(item)
            self._record("FACT_OBSERVED" if fresh else "DUPLICATE_OBSERVATION", {k:v for k,v in item.items() if k != "new"})
        return {"parsed_count": len(parsed), "new_fact_count": sum(x["new"] for x in parsed),
                "parsed": parsed, "not_learned": rejected, "memory_size": len(self.memory.facts)}

    def ask(self, question):
        result = InferenceEngine(self.memory).answer_question(question)
        self._record("QUESTION_ANSWERED", {"question": question, "status": result.get("status", "UNKNOWN"),
                                           "proof_count": len(result.get("proofs", []))})
        return result

    def snapshot(self):
        return {"schema_version": SCHEMA_VERSION,
                "facts": [asdict(f) for f in self.memory.facts],
                "events": [dict(e) for e in self.events]}

    @classmethod
    def restore(cls, data):
        if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
            raise ValueError("unsupported cognitive-cycle snapshot schema")
        if not isinstance(data.get("facts"), list) or not isinstance(data.get("events"), list):
            raise ValueError("snapshot facts and events must be lists")
        facts = [Fact(**item) for item in data["facts"] if isinstance(item, dict)]
        if len(facts) != len(data["facts"]):
            raise ValueError("invalid fact record")
        cycle = cls(facts, data["events"])
        if [e["sequence"] for e in cycle.events] != list(range(1, len(cycle.events)+1)):
            raise ValueError("event sequence must be contiguous and ordered")
        return cycle

    def save(self, path):
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.snapshot(), ensure_ascii=False, indent=2, sort_keys=True)+"\n", encoding="utf-8")

    @classmethod
    def load(cls, path):
        return cls.restore(json.loads(Path(path).read_text(encoding="utf-8")))
