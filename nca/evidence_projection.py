"""Narrow prototype: map active lifecycle evidence records onto inference proof facts.

This module does not change the cognitive cycle. It preserves evidence IDs across
FactMemory's exact-fact deduplication so proof provenance can be audited.
"""
from __future__ import annotations

from dataclasses import asdict
from .evidence_lifecycle import EvidenceLifecycle
from .facts import Fact, FactMemory


class EvidenceProjection:
    """Active FactMemory plus stable record IDs for each projected Fact key."""

    def __init__(self, lifecycle: EvidenceLifecycle):
        if not isinstance(lifecycle, EvidenceLifecycle):
            raise TypeError("lifecycle must be an EvidenceLifecycle")
        self.memory = FactMemory()
        self.evidence_ids_by_fact: dict[tuple, list[str]] = {}
        for record in lifecycle.records:
            if record.state != "ACTIVE":
                continue
            key = record.fact.key()
            self.memory.add(record.fact)
            self.evidence_ids_by_fact.setdefault(key, []).append(record.evidence_id)

    def annotate_proofs(self, proofs: list[dict]) -> list[dict]:
        """Return copied proofs with all active evidence IDs attached per fact."""
        if not isinstance(proofs, list):
            raise TypeError("proofs must be a list")
        annotated = []
        for proof in proofs:
            if not isinstance(proof, dict) or not isinstance(proof.get("facts"), list):
                raise ValueError("invalid inference proof")
            copied = dict(proof)
            copied_facts = []
            for item in proof["facts"]:
                if not isinstance(item, dict):
                    raise ValueError("invalid proof fact")
                fact = Fact(**item)
                evidence_ids = self.evidence_ids_by_fact.get(fact.key())
                if not evidence_ids:
                    raise ValueError("proof fact is absent from active evidence projection")
                copied_facts.append({**asdict(fact), "evidence_ids": list(evidence_ids)})
            copied["facts"] = copied_facts
            annotated.append(copied)
        return annotated
