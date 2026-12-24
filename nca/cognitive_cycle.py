"""First bounded symbolic cognition loop with traceable evidence revision."""
from __future__ import annotations
from dataclasses import asdict
import json
from pathlib import Path
from .facts import Fact, FactMemory, FactRevision
from .inference import InferenceEngine

SCHEMA_VERSION = 2

class CognitiveCycle:
    def __init__(self, facts=(), events=(), revisions=()):
        self.memory = FactMemory(facts, revisions)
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

    def observe(self, text, source="user", evidence_override=None):
        if not isinstance(text, str) or not text.strip() or not isinstance(source, str) or not source.strip():
            raise ValueError("observation text and source must be non-empty strings")
        known = {fact.key() for fact in self.memory.all_facts}
        revision_count_before = len(self.memory.revisions)
        results = self.memory.ingest(text, source, evidence_override=evidence_override)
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
            self._record("FACT_OBSERVED" if fresh else "DUPLICATE_OBSERVATION",
                         {k:v for k,v in item.items() if k != "new"})
        for revision in self.memory.revisions[revision_count_before:]:
            revision_event = asdict(revision)
            revision_event["revision_sequence"] = revision_event.pop("sequence")
            self._record("FACT_REVISED", revision_event)
        return {"parsed_count": len(parsed), "new_fact_count": sum(x["new"] for x in parsed),
                "parsed": parsed, "not_learned": rejected, "memory_size": len(self.memory.facts),
                "archive_size": len(self.memory.all_facts),
                "revision_count": len(self.memory.revisions)}

    def revise_exact(self, previous_fact, replacement_fact, source: str, reason: str = "EXPLICIT_ORDINAL_CORRECTION"):
        """Append a replacement linked to one exact active archived fact."""
        if previous_fact not in self.memory.facts or previous_fact not in self.memory.all_facts:
            raise ValueError("correction target must be an exact active archived fact")
        if replacement_fact.subject != previous_fact.subject or replacement_fact.relation != previous_fact.relation:
            raise ValueError("replacement must preserve target subject and relation")
        if (replacement_fact.object, replacement_fact.polarity) == (previous_fact.object, previous_fact.polarity):
            raise ValueError("replacement must change object or polarity")
        if replacement_fact.source != source:
            raise ValueError("replacement source must match the current observation")
        if not self.memory.add(replacement_fact):
            raise ValueError("replacement fact already exists in archive")
        self._record("FACT_OBSERVED", {
            "subject": replacement_fact.subject, "relation": replacement_fact.relation,
            "object": replacement_fact.object, "polarity": replacement_fact.polarity,
            "source": replacement_fact.source,
        })
        revision = FactRevision(
            revision_id=f"revision:{len(self.memory.revisions)+1}",
            subject=previous_fact.subject, relation=previous_fact.relation,
            previous_source=previous_fact.source, replacement_source=replacement_fact.source,
            previous_object=previous_fact.object, replacement_object=replacement_fact.object,
            previous_polarity=previous_fact.polarity, replacement_polarity=replacement_fact.polarity,
            reason=reason, sequence=len(self.memory.revisions)+1,
            previous_evidence=previous_fact.evidence, replacement_evidence=replacement_fact.evidence,
        )
        self.memory.add_revision(revision)
        payload = asdict(revision)
        payload["revision_sequence"] = payload.pop("sequence")
        self._record("FACT_REVISED", payload)
        return revision

    def ask(self, question):
        result = InferenceEngine(self.memory).answer_question(question)
        self._record("QUESTION_ANSWERED", {"question": question, "status": result.get("status", "UNKNOWN"),
                                           "proof_count": len(result.get("proofs", []))})
        return result

    def snapshot(self):
        return {"schema_version": SCHEMA_VERSION,
                "facts": [asdict(f) for f in self.memory.all_facts],
                "revisions": [asdict(r) for r in self.memory.revisions],
                "events": [dict(e) for e in self.events]}

    @classmethod
    def restore(cls, data):
        if not isinstance(data, dict) or data.get("schema_version") not in {1, SCHEMA_VERSION}:
            raise ValueError("unsupported cognitive-cycle snapshot schema")
        if not isinstance(data.get("facts"), list) or not isinstance(data.get("events"), list):
            raise ValueError("snapshot facts and events must be lists")
        facts = [Fact(**item) for item in data["facts"] if isinstance(item, dict)]
        if len(facts) != len(data["facts"]):
            raise ValueError("invalid fact record")
        revisions_data = data.get("revisions", [])
        if not isinstance(revisions_data, list):
            raise ValueError("snapshot revisions must be a list")
        revisions = [FactRevision(**item) for item in revisions_data if isinstance(item, dict)]
        if len(revisions) != len(revisions_data):
            raise ValueError("invalid fact revision record")
        cycle = cls(facts, data["events"], revisions)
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
