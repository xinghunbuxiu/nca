"""Persistent, evidence-linked records for bounded symbolic derivations.

A derivation is never inserted into FactMemory as if it were a user assertion.
The archive stores exact parent fact identities and a versioned rule identity.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass
from typing import Callable, Iterable
from types import MappingProxyType

from .facts import Fact, FactMemory


_STATUSES = {"ACTIVE", "STALE", "INVALIDATED", "UNVERIFIABLE"}


def _supports_transitivity(conclusion: dict, parents: tuple[Fact, ...]) -> bool:
    if len(parents) < 2 or conclusion.get("relation") != "IS_A":
        return False
    if any(f.relation != "IS_A" or not f.polarity for f in parents):
        return False
    nodes = [parents[0].subject] + [fact.object for fact in parents]
    return (len(nodes) == len(set(nodes))
            and parents[0].subject == conclusion.get("subject")
            and parents[-1].object == conclusion.get("object")
            and all(a.object == b.subject for a, b in zip(parents, parents[1:])))


def _supports_inherited_requirement(conclusion: dict, parents: tuple[Fact, ...]) -> bool:
    if len(parents) < 2 or conclusion.get("relation") != "REQUIRES":
        return False
    path, requirement = parents[:-1], parents[-1]
    nodes = [path[0].subject] + [fact.object for fact in path]
    return (
        len(nodes) == len(set(nodes))
        and all(f.relation == "IS_A" and f.polarity for f in path)
        and all(a.object == b.subject for a, b in zip(path, path[1:]))
        and path[0].subject == conclusion.get("subject")
        and path[-1].object == requirement.subject
        and requirement.relation == "REQUIRES" and requirement.polarity
        and requirement.object == conclusion.get("object")
    )


@dataclass(frozen=True)
class RuleDefinition:
    """One immutable, version-addressed structural inference rule."""
    rule_id: str
    version: str
    validator_id: str
    validator: Callable[[dict, tuple[Fact, ...]], bool]


class RuleRegistry:
    """Immutable registry retaining validators for explicitly supported history."""
    def __init__(self, definitions: Iterable[RuleDefinition],
                 current_versions: dict[str, str]) -> None:
        try:
            entries = tuple(definitions)
        except TypeError:
            raise ValueError("rule definitions must be iterable") from None
        keyed = {}
        for item in entries:
            if not isinstance(item, RuleDefinition):
                raise ValueError("every rule definition must be a RuleDefinition")
            if (not isinstance(item.rule_id, str) or not item.rule_id.strip()
                    or not isinstance(item.version, str) or not item.version.strip()
                    or not isinstance(item.validator_id, str) or not item.validator_id.strip()
                    or not callable(item.validator)):
                raise ValueError("rule definition identity and validator must be valid")
            key = (item.rule_id, item.version)
            if key in keyed:
                raise ValueError("duplicate rule definition")
            keyed[key] = item
        if not isinstance(current_versions, dict):
            raise ValueError("current rule versions must be a mapping")
        current = dict(current_versions)
        if any(not isinstance(key, str) or not key.strip()
               or not isinstance(value, str) or not value.strip()
               for key, value in current.items()):
            raise ValueError("rule identities and versions must be non-empty strings")
        if any((rule_id, version) not in keyed for rule_id, version in current.items()):
            raise ValueError("current rule version must have a registered definition")
        self._definitions = MappingProxyType(keyed)
        self.current_versions = MappingProxyType(current)

    def get(self, rule_id: str, version: str) -> RuleDefinition | None:
        return self._definitions.get((rule_id, version))

    def current_version(self, rule_id: str) -> str | None:
        return self.current_versions.get(rule_id)

    def validate(self, rule_id: str, version: str,
                 conclusion: dict, parents: tuple[Fact, ...]) -> bool:
        definition = self.get(rule_id, version)
        return bool(definition and definition.validator(conclusion, parents))


RULE_REGISTRY = RuleRegistry(
    definitions=(
        RuleDefinition("IS_A_TRANSITIVITY", "1", "simple-acyclic-is-a-path-v1",
                       _supports_transitivity),
        RuleDefinition("IS_A_INHERITS_REQUIRES", "1",
                       "acyclic-is-a-path-inherits-requires-v1",
                       _supports_inherited_requirement),
    ),
    current_versions={
        "IS_A_TRANSITIVITY": "1",
        "IS_A_INHERITS_REQUIRES": "1",
    },
)
# Read-only compatibility view; new derivations must use the current registered version.
RULE_VERSIONS = RULE_REGISTRY.current_versions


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

    def __init__(self, session_id: str, records: Iterable[DerivationRecord] = (),
                 rule_registry: RuleRegistry = RULE_REGISTRY) -> None:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id must be a non-empty string")
        self.session_id = session_id
        self.rule_registry = rule_registry
        self.records = list(records)
        self._validate_structure()

    @staticmethod
    def _validate_conclusion(conclusion: dict) -> None:
        if (not isinstance(conclusion, dict)
                or set(conclusion) != {"subject", "relation", "object", "polarity"}
                or any(not isinstance(conclusion[key], str) or not conclusion[key].strip()
                       for key in ("subject", "relation", "object"))
                or not isinstance(conclusion["polarity"], bool)):
            raise ValueError("invalid derivation conclusion")

    def add(self, conclusion: dict, rule_id: str, rule_version: str,
            parents: Iterable[Fact], memory: FactMemory) -> DerivationRecord:
        self._validate_conclusion(conclusion)
        if not isinstance(rule_id, str) or not isinstance(rule_version, str):
            raise ValueError("invalid derivation rule identity")
        if self.rule_registry.current_version(rule_id) is None:
            raise ValueError("unknown derivation rule")
        if rule_version != self.rule_registry.current_version(rule_id):
            raise ValueError("unsupported derivation rule version")
        parent_facts = tuple(parents)
        if not parent_facts or len({fact.key() for fact in parent_facts}) != len(parent_facts):
            raise ValueError("derivation requires unique parent facts")
        archived = {fact.key(): fact for fact in memory.all_facts}
        if any(parent.key() not in archived for parent in parent_facts):
            raise ValueError("every parent must exist in the fact archive")
        if any(parent.key() not in {fact.key() for fact in memory.facts} for parent in parent_facts):
            raise ValueError("new derivations require active parent facts")
        if not self.rule_registry.validate(rule_id, rule_version, conclusion, parent_facts):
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
                status = ("ACTIVE" if self.rule_registry.validate(
                    record.rule_id, record.rule_version, record.conclusion, parents)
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
    def restore(cls, payload: dict, memory: FactMemory,
                rule_registry: RuleRegistry = RULE_REGISTRY) -> "DerivedFactArchive":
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
            if (not isinstance(item["derivation_id"], str)
                    or not isinstance(item["created_sequence"], int)
                    or isinstance(item["created_sequence"], bool)
                    or item["created_sequence"] < 1):
                raise ValueError("invalid derivation identity or sequence")
            cls._validate_conclusion(item["conclusion"])
            if not isinstance(item["rule_id"], str) or not isinstance(item["rule_version"], str):
                raise ValueError("invalid derivation rule identity")
            if item["status"] != "ACTIVE":
                raise ValueError("stored derivation status must be ACTIVE at creation")
            refs = item["parent_fact_refs"]
            if not isinstance(refs, list) or not refs:
                raise ValueError("derivation must contain parent fact references")
            fact_fields = {"subject", "relation", "object", "polarity", "evidence", "source"}
            if any(not isinstance(ref, dict) or set(ref) != fact_fields
                   or any(not isinstance(ref[key], str) or not ref[key].strip()
                          for key in ("subject", "relation", "object", "evidence", "source"))
                   or not isinstance(ref["polarity"], bool) for ref in refs):
                raise ValueError("derivation parent reference has an invalid shape")
            try:
                parents = tuple(archived[cls._ref_key(ref)] for ref in refs)
            except (KeyError, TypeError):
                raise ValueError("derivation parent reference is missing or forged") from None
            if len({fact.key() for fact in parents}) != len(parents):
                raise ValueError("derivation parent references must be unique")
            # Known historical definitions are fully revalidated. Retired/unknown
            # versions remain loadable for audit, but reconcile() marks them INVALIDATED.
            if (rule_registry.get(item["rule_id"], item["rule_version"]) is not None
                    and not rule_registry.validate(
                        item["rule_id"], item["rule_version"], item["conclusion"], parents)):
                raise ValueError("derivation parents do not prove its conclusion")
            records.append(DerivationRecord(
                item["derivation_id"], deepcopy(item["conclusion"]), item["rule_id"],
                item["rule_version"], tuple(deepcopy(ref) for ref in refs),
                item["created_sequence"], item["status"]))
        archive = cls(payload["session_id"], records, rule_registry=rule_registry)
        return archive

    def _validate_structure(self) -> None:
        if not isinstance(self.records, list):
            raise ValueError("derivation records must be an ordered list")
        ids = set()
        for index, record in enumerate(self.records, 1):
            if not isinstance(record, DerivationRecord):
                raise ValueError("invalid derivation record object")
            self._validate_conclusion(record.conclusion)
            if (not isinstance(record.rule_id, str) or not isinstance(record.rule_version, str)
                    or not isinstance(record.status, str) or record.status != "ACTIVE"
                    or not isinstance(record.parent_fact_refs, tuple) or not record.parent_fact_refs):
                raise ValueError("invalid derivation record fields")
            if (record.derivation_id != f"{self.session_id}:derivation:{index}"
                    or isinstance(record.created_sequence, bool)
                    or record.created_sequence != index):
                raise ValueError("derivation IDs and sequence must be contiguous")
            if record.derivation_id in ids:
                raise ValueError("duplicate derivation ID")
            ids.add(record.derivation_id)
            fact_fields = {"subject", "relation", "object", "polarity", "evidence", "source"}
            for ref in record.parent_fact_refs:
                if (not isinstance(ref, dict) or set(ref) != fact_fields
                        or any(not isinstance(ref[key], str) or not ref[key].strip()
                               for key in ("subject", "relation", "object", "evidence", "source"))
                        or not isinstance(ref["polarity"], bool)):
                    raise ValueError("invalid derivation parent reference")
            if len({self._ref_key(ref) for ref in record.parent_fact_refs}) != len(record.parent_fact_refs):
                raise ValueError("derivation parent references must be unique")
            if record.status not in _STATUSES:
                raise ValueError("invalid derivation status")
