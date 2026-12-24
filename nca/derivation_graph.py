"""Typed, append-only dependency graph for multi-level derivation lineage.

This layer qualifies provenance and lifecycle propagation only. It deliberately
does not execute inference rules or promote conclusions into FactMemory.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Iterable

from .facts import Fact, FactMemory


@dataclass(frozen=True)
class DerivationNode:
    derivation_id: str
    session_id: str
    sequence: int
    conclusion: dict
    rule_id: str
    rule_version: str
    parent_refs: tuple[dict, ...]


class DerivationGraph:
    """Typed FACT/DERIVATION edges with topological and status validation."""

    SCHEMA_VERSION = 1
    _FACT_FIELDS = {"subject", "relation", "object", "polarity", "evidence", "source"}

    def __init__(self, session_id: str, nodes: Iterable[DerivationNode] = ()) -> None:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id must be a non-empty string")
        self.session_id = session_id
        self.nodes = list(nodes)
        self._validate_structure()

    @classmethod
    def fact_ref(cls, fact: Fact) -> dict:
        return {"kind": "FACT", "fact": {
            "subject": fact.subject, "relation": fact.relation, "object": fact.object,
            "polarity": fact.polarity, "evidence": fact.evidence, "source": fact.source,
        }}

    @staticmethod
    def derivation_ref(session_id: str, derivation_id: str) -> dict:
        return {"kind": "DERIVATION", "session_id": session_id,
                "derivation_id": derivation_id}

    def add(self, conclusion: dict, rule_id: str, rule_version: str,
            parent_refs: Iterable[dict], memory: FactMemory) -> DerivationNode:
        self._validate_conclusion(conclusion)
        if (not isinstance(rule_id, str) or not rule_id.strip()
                or not isinstance(rule_version, str) or not rule_version.strip()):
            raise ValueError("rule identity must be non-empty")
        refs = tuple(deepcopy(ref) for ref in parent_refs)
        if not refs:
            raise ValueError("derivation requires at least one parent")
        keys = [self._ref_identity(ref) for ref in refs]
        if len(keys) != len(set(keys)):
            raise ValueError("parent references must be unique")
        for ref in refs:
            self._resolve(ref, memory, require_active=True)
        sequence = len(self.nodes) + 1
        node = DerivationNode(
            f"{self.session_id}:graph-derivation:{sequence}", self.session_id,
            sequence, deepcopy(conclusion), rule_id, rule_version, refs)
        self.nodes.append(node)
        return node

    @classmethod
    def _validate_conclusion(cls, value: dict) -> None:
        if (not isinstance(value, dict)
                or set(value) != {"subject", "relation", "object", "polarity"}
                or any(not isinstance(value[k], str) or not value[k].strip()
                       for k in ("subject", "relation", "object"))
                or not isinstance(value["polarity"], bool)):
            raise ValueError("invalid derivation conclusion")

    @classmethod
    def _ref_identity(cls, ref: dict) -> tuple:
        if not isinstance(ref, dict) or not isinstance(ref.get("kind"), str):
            raise ValueError("invalid typed parent reference")
        if ref["kind"] == "FACT":
            if set(ref) != {"kind", "fact"} or not isinstance(ref["fact"], dict):
                raise ValueError("invalid FACT parent reference")
            fact = ref["fact"]
            if (set(fact) != cls._FACT_FIELDS
                    or any(not isinstance(fact[k], str) or not fact[k].strip()
                           for k in ("subject", "relation", "object", "evidence", "source"))
                    or not isinstance(fact["polarity"], bool)):
                raise ValueError("invalid FACT parent identity")
            return ("FACT", *(fact[k] for k in
                    ("subject", "relation", "object", "polarity", "evidence", "source")))
        if ref["kind"] == "DERIVATION":
            if (set(ref) != {"kind", "session_id", "derivation_id"}
                    or not isinstance(ref["session_id"], str)
                    or not isinstance(ref["derivation_id"], str)
                    or not ref["session_id"].strip() or not ref["derivation_id"].strip()):
                raise ValueError("invalid DERIVATION parent reference")
            return ("DERIVATION", ref["session_id"], ref["derivation_id"])
        raise ValueError("unknown parent reference kind")

    def _resolve(self, ref: dict, memory: FactMemory,
                 require_active: bool = False) -> DerivationNode | Fact:
        identity = self._ref_identity(ref)
        if identity[0] == "FACT":
            key = identity[1:]
            match = next((fact for fact in memory.all_facts if fact.key() == key), None)
            if match is None:
                raise ValueError("FACT parent is missing from archive")
            if require_active and match not in memory.facts:
                raise ValueError("new derivations require active FACT parents")
            return match
        if identity[1] != self.session_id:
            raise ValueError("DERIVATION parent belongs to another session")
        match = next((node for node in self.nodes
                      if node.derivation_id == identity[2]), None)
        if match is None:
            raise ValueError("DERIVATION parent must reference an earlier node")
        return match

    def resolved_premises(self, parent_refs: Iterable[dict], memory: FactMemory):
        """Resolve typed refs without coercing derived conclusions into Facts."""
        from .typed_derivation_rules import ResolvedPremise
        result = []
        for ref in parent_refs:
            value = self._resolve(ref, memory)
            if isinstance(value, Fact):
                claim = {"subject": value.subject, "relation": value.relation,
                         "object": value.object, "polarity": value.polarity}
                result.append(ResolvedPremise("FACT", claim, ("FACT", *value.key())))
            else:
                result.append(ResolvedPremise(
                    "DERIVATION", deepcopy(value.conclusion),
                    ("DERIVATION", value.derivation_id)))
        return tuple(result)

    def add_validated(self, conclusion: dict, rule_id: str, rule_version: str,
                      parent_refs: Iterable[dict], memory: FactMemory,
                      registry=None) -> DerivationNode:
        """Append only when the exact typed rule/version accepts resolved premises."""
        from .typed_derivation_rules import TYPED_RULE_REGISTRY
        registry = registry or TYPED_RULE_REGISTRY
        refs = tuple(deepcopy(ref) for ref in parent_refs)
        premises = self.resolved_premises(refs, memory)
        if not registry.validate(rule_id, rule_version, conclusion, premises):
            raise ValueError("typed premises do not prove the declared conclusion")
        return self.add(conclusion, rule_id, rule_version, refs, memory)

    def reconcile(self, memory: FactMemory, registry=None) -> list[dict]:
        """Project lineage and exact historical rule validity without rewriting nodes."""
        from .typed_derivation_rules import TYPED_RULE_REGISTRY
        registry = registry or TYPED_RULE_REGISTRY
        statuses: dict[str, str] = {}
        output = []
        for node in self.nodes:
            parent_statuses = []
            for ref in node.parent_refs:
                identity = self._ref_identity(ref)
                if identity[0] == "FACT":
                    try:
                        fact = self._resolve(ref, memory)
                        parent_statuses.append(
                            "ACTIVE" if fact in memory.facts else "STALE")
                    except ValueError:
                        parent_statuses.append("UNVERIFIABLE")
                else:
                    parent_statuses.append(statuses.get(identity[2], "UNVERIFIABLE"))
            if "UNVERIFIABLE" in parent_statuses:
                status = "UNVERIFIABLE"
            elif "STALE" in parent_statuses:
                status = "STALE"
            elif "INVALIDATED" in parent_statuses:
                status = "INVALIDATED"
            else:
                premises = self.resolved_premises(node.parent_refs, memory)
                status = ("ACTIVE" if registry.validate(
                    node.rule_id, node.rule_version, node.conclusion, premises)
                    else "INVALIDATED")
            statuses[node.derivation_id] = status
            output.append({"derivation_id": node.derivation_id, "status": status})
        return output

    def active_conclusions(self, memory: FactMemory, registry=None) -> list[dict]:
        """Return only conclusions whose full lineage and exact rule version are ACTIVE.

        This is an explicit admission boundary for downstream query code. It does
        not add conclusions to FactMemory or make them direct user assertions.
        """
        statuses = {
            item["derivation_id"]: item["status"]
            for item in self.reconcile(memory, registry=registry)
        }
        return [
            {
                "derivation_id": node.derivation_id,
                "conclusion": deepcopy(node.conclusion),
                "rule_id": node.rule_id,
                "rule_version": node.rule_version,
                "parent_refs": [deepcopy(ref) for ref in node.parent_refs],
            }
            for node in self.nodes
            if statuses.get(node.derivation_id) == "ACTIVE"
        ]

    def find_active_conclusions(self, memory: FactMemory, subject: str,
                                relation: str, object_: str,
                                polarity: bool = True, registry=None) -> list[dict]:
        """Exact-claim lookup over ACTIVE derivations only; no fuzzy matching."""
        if (not all(isinstance(value, str) and value.strip()
                    for value in (subject, relation, object_))
                or not isinstance(polarity, bool)):
            raise ValueError("claim lookup requires non-empty strings and boolean polarity")
        return [
            item for item in self.active_conclusions(memory, registry=registry)
            if item["conclusion"] == {
                "subject": subject, "relation": relation,
                "object": object_, "polarity": polarity,
            }
        ]

    def snapshot(self) -> dict:
        return {"schema_version": self.SCHEMA_VERSION, "session_id": self.session_id,
                "nodes": [{
                    "derivation_id": node.derivation_id, "session_id": node.session_id,
                    "sequence": node.sequence, "conclusion": deepcopy(node.conclusion),
                    "rule_id": node.rule_id, "rule_version": node.rule_version,
                    "parent_refs": [deepcopy(ref) for ref in node.parent_refs],
                } for node in self.nodes]}

    @classmethod
    def restore(cls, payload: dict, memory: FactMemory) -> "DerivationGraph":
        if (not isinstance(payload, dict)
                or set(payload) != {"schema_version", "session_id", "nodes"}
                or payload["schema_version"] != cls.SCHEMA_VERSION
                or not isinstance(payload["nodes"], list)):
            raise ValueError("invalid derivation graph snapshot")
        nodes = []
        graph = cls(payload["session_id"])
        for item in payload["nodes"]:
            expected = {"derivation_id", "session_id", "sequence", "conclusion",
                        "rule_id", "rule_version", "parent_refs"}
            if not isinstance(item, dict) or set(item) != expected:
                raise ValueError("invalid derivation graph node")
            if not isinstance(item["parent_refs"], list):
                raise ValueError("parent_refs must be a list")
            if (not isinstance(item["derivation_id"], str)
                    or not isinstance(item["session_id"], str)
                    or not isinstance(item["sequence"], int)
                    or isinstance(item["sequence"], bool)
                    or not isinstance(item["rule_id"], str)
                    or not isinstance(item["rule_version"], str)):
                raise ValueError("invalid derivation graph node identity or rule fields")
            graph._validate_conclusion(item["conclusion"])
            for ref in item["parent_refs"]:
                graph._ref_identity(ref)
                graph._resolve(ref, memory)
            node = DerivationNode(
                item["derivation_id"], item["session_id"], item["sequence"],
                deepcopy(item["conclusion"]), item["rule_id"], item["rule_version"],
                tuple(deepcopy(ref) for ref in item["parent_refs"]))
            graph.nodes.append(node)
            graph._validate_structure()
        return graph

    def _validate_structure(self) -> None:
        seen = set()
        for sequence, node in enumerate(self.nodes, 1):
            if (not isinstance(node, DerivationNode)
                    or not isinstance(node.session_id, str)
                    or node.session_id != self.session_id
                    or not isinstance(node.sequence, int)
                    or isinstance(node.sequence, bool)
                    or node.sequence != sequence
                    or not isinstance(node.derivation_id, str)
                    or node.derivation_id !=
                       f"{self.session_id}:graph-derivation:{sequence}"):
                raise ValueError("graph node identity and order must be contiguous")
            self._validate_conclusion(node.conclusion)
            if (not isinstance(node.rule_id, str) or not node.rule_id.strip()
                    or not isinstance(node.rule_version, str) or not node.rule_version.strip()
                    or not isinstance(node.parent_refs, tuple) or not node.parent_refs):
                raise ValueError("invalid graph node fields")
            identities = [self._ref_identity(ref) for ref in node.parent_refs]
            if len(identities) != len(set(identities)):
                raise ValueError("parent references must be unique")
            for identity in identities:
                if identity[0] == "DERIVATION":
                    if identity[1] != self.session_id or identity[2] not in seen:
                        raise ValueError("derived parents must be earlier nodes in this session")
            seen.add(node.derivation_id)
