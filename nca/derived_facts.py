"""Persistent, evidence-linked records for bounded symbolic derivations.

A derivation is never inserted into FactMemory as if it were a user assertion.
The archive stores exact parent fact identities and a versioned rule identity.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass
from typing import Iterable

from .facts import Fact, FactMemory


RULE_VERSIONS = {
    "IS_A_TRANSITIVITY": "1",
    "IS_A_INHERITS_REQUIRES": "1",
}
_STATUSES = {"ACTIVE", "STALE", "INVALIDATED", "UNVERIFIABLE"}


def fact_ref(fact: Fact) -> dict:
    return asdict(fact)


@dataclass(frozen=True)
class DerivationRecord:
    derivation_id: str
    conclusion: dict
    rule_id: str
    rule_version: str
    parent_fact_refs: tuple[dict, ...]
    created_sequence: int
    status: str = "ACTIVE"


class DerivedFactArchive:
    """Append-only derivation archive with restore-time lineage validation."""

    def __init__(self, session_id: str, records: Iterable[DerivationRecord] = ()) -> None:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id must be a non-empty string")
        self.session_id = session_id
        self.records = list(records)
        self._validate_structure()

    def add(self, conclusion: dict, rule_id: str, rule_version: str,
            parents: Iterable[Fact], memory: FactMemory) -> DerivationRecord:
        if rule_id not in RULE_VERSIONS:
            raise ValueError("unknown derivation rule")
        if rule_version != RULE_VERSIONS[rule_id]:
            raise ValueError("unsupported derivation rule version")
        parent_facts = tuple(parents)
        if not parent_facts or len({fact.key() for fact in parent_facts}) != len(parent_facts):
            raise ValueError("derivation requires unique parent facts")
        archived = {fact.key(): fact for fact in memory.all_facts}
        if any(parent.key() not in archived for parent in parent_facts):
            raise ValueError("every parent must exist in the fact archive")
        if any(parent.key() not in {fact.key() for fact in memory.facts} for parent in parent_facts):
            raise ValueError("new derivations require active parent facts")
        if not self._supports(conclusion, rule_id, parent_facts):
            raise ValueError("parent facts do not prove the declared conclusion")
        parent_refs = tuple(fact_ref(fact) for fact in parent_facts)
        for existing in self.records:
            if (existing.conclusion == conclusion
                    and existing.rule_id == rule_id
                    and existing.rule_version == rule_version
                    and existing.parent_fact_refs == parent_refs):
                return existing
        sequence = len(self.records) + 1
        record = DerivationRecord(
            derivation_id=f"{self.session_id}:derivation:{sequence}",
            conclusion=deepcopy(conclusion), rule_id=rule_id,
            rule_version=rule_version,
            parent_fact_refs=parent_refs,
            created_sequence=sequence,
        )
        self.records.append(record)
        return record

    @staticmethod
    def _supports(conclusion: dict, rule_id: str, parents: tuple[Fact, ...]) -> bool:
        if (not isinstance(conclusion, dict)
                or set(conclusion) != {"subject", "relation", "object", "polarity"}
                or not isinstance(conclusion.get("subject"), str)
                or not isinstance(conclusion.get("relation"), str)
                or not isinstance(conclusion.get("object"), str)
                or conclusion.get("polarity") is not True):
            return False
        if rule_id == "IS_A_TRANSITIVITY":
            if len(parents) < 2 or conclusion["relation"] != "IS_A":
                return False
            if any(f.relation != "IS_A" or not f.polarity for f in parents):
                return False
            nodes = [parents[0].subject] + [fact.object for fact in parents]
            return (len(nodes) == len(set(nodes))
                    and parents[0].subject == conclusion["subject"]
                    and parents[-1].object == conclusion["object"]
                    and all(a.object == b.subject for a, b in zip(parents, parents[1:])))
        if rule_id == "IS_A_INHERITS_REQUIRES":
            if len(parents) < 2 or conclusion["relation"] != "REQUIRES":
                return False
            path, requirement = parents[:-1], parents[-1]
            nodes = [path[0].subject] + [fact.object for fact in path]
            return (
                len(nodes) == len(set(nodes))
                and all(f.relation == "IS_A" and f.polarity for f in path)
                and all(a.object == b.subject for a, b in zip(path, path[1:]))
                and path[0].subject == conclusion["subject"]
                and path[-1].object == requirement.subject
                and requirement.relation == "REQUIRES" and requirement.polarity
                and requirement.object == conclusion["object"]
            )
        return False

    def reconcile(self, memory: FactMemory) -> list[DerivationRecord]:
        """Return status projections; never rewrites archived record history."""
        archived = {fact.key(): fact for fact in memory.all_facts}
        active = {fact.key() for fact in memory.facts}
        output = []
        for record in self.records:
            refs = record.parent_fact_refs
            keys = [self._ref_key(ref) for ref in refs]
            if any(key not in archived for key in keys):
                status = "UNVERIFIABLE"
            elif any(key not in active for key in keys):
                status = "STALE"
            else:
                parents = tuple(archived[key] for key in keys)
                status = ("ACTIVE" if record.rule_version == RULE_VERSIONS.get(record.rule_id)
                          and self._supports(record.conclusion, record.rule_id, parents)
                          else "INVALIDATED")
            output.append(DerivationRecord(
                record.derivation_id, deepcopy(record.conclusion), record.rule_id,
                record.rule_version, tuple(deepcopy(ref) for ref in refs),
                record.created_sequence, status))
        return output

    @staticmethod
    def _ref_key(ref: dict) -> tuple:
        return (ref["subject"], ref["relation"], ref["object"], ref["polarity"],
                ref["evidence"], ref["source"])

    def snapshot(self) -> dict:
        return {
            "schema_version": 1,
            "session_id": self.session_id,
            "records": [{
                **asdict(record),
                "parent_fact_refs": [deepcopy(ref) for ref in record.parent_fact_refs],
            } for record in self.records],
        }

    @classmethod
    def restore(cls, payload: dict, memory: FactMemory) -> "DerivedFactArchive":
        if not isinstance(payload, dict) or set(payload) != {"schema_version", "session_id", "records"}:
            raise ValueError("invalid derivation archive snapshot")
        if payload["schema_version"] != 1 or not isinstance(payload["records"], list):
            raise ValueError("unsupported derivation archive schema")
        records = []
        archived = {fact.key(): fact for fact in memory.all_facts}
        for item in payload["records"]:
            expected = {"derivation_id", "conclusion", "rule_id", "rule_version",
                        "parent_fact_refs", "created_sequence", "status"}
            if not isinstance(item, dict) or set(item) != expected:
                raise ValueError("invalid derivation record")
            if item["rule_id"] not in RULE_VERSIONS or item["rule_version"] != RULE_VERSIONS[item["rule_id"]]:
                raise ValueError("unknown or mismatched derivation rule version")
            if item["status"] != "ACTIVE":
                raise ValueError("stored derivation status must be ACTIVE at creation")
            refs = item["parent_fact_refs"]
            if not isinstance(refs, list) or not refs:
                raise ValueError("derivation must contain parent fact references")
            try:
                parents = tuple(archived[cls._ref_key(ref)] for ref in refs)
            except (KeyError, TypeError):
                raise ValueError("derivation parent reference is missing or forged") from None
            if len({fact.key() for fact in parents}) != len(parents):
                raise ValueError("derivation parent references must be unique")
            if not cls._supports(item["conclusion"], item["rule_id"], parents):
                raise ValueError("derivation parents do not prove its conclusion")
            records.append(DerivationRecord(
                item["derivation_id"], deepcopy(item["conclusion"]), item["rule_id"],
                item["rule_version"], tuple(deepcopy(ref) for ref in refs),
                item["created_sequence"], item["status"]))
        archive = cls(payload["session_id"], records)
        return archive

    def _validate_structure(self) -> None:
        ids = set()
        for index, record in enumerate(self.records, 1):
            if record.derivation_id != f"{self.session_id}:derivation:{index}" or record.created_sequence != index:
                raise ValueError("derivation IDs and sequence must be contiguous")
            if record.derivation_id in ids:
                raise ValueError("duplicate derivation ID")
            ids.add(record.derivation_id)
            if record.status not in _STATUSES:
                raise ValueError("invalid derivation status")
