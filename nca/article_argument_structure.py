"""Evidence-grounded argument structure, distinct from generic claim relations.

This contract records candidate rhetorical roles and directed argument links.
It validates references and provenance; it does not infer roles or prove logic.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass


ARGUMENT_ROLES = frozenset({
    "THESIS", "PREMISE", "SUPPORTING_EVIDENCE", "COUNTERARGUMENT",
    "REBUTTAL", "QUALIFICATION", "INTERMEDIATE_CONCLUSION", "UNRESOLVED",
})
ARGUMENT_ATTRIBUTIONS = frozenset({
    "AUTHOR_STATED", "INTERPRETER_INFERRED", "UNRESOLVED",
})
ARGUMENT_LINK_KINDS = frozenset({"SUPPORTS", "ATTACKS", "QUALIFIES", "RESPONDS_TO"})


def _required(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")


def _validate_evidence(values: tuple[str, ...], known: set[str], field: str) -> None:
    if not isinstance(values, tuple) or not values:
        raise ValueError(f"{field} requires evidence span references")
    if any(not isinstance(item, str) or not item.strip() for item in values):
        raise ValueError(f"{field} evidence IDs must be non-empty strings")
    if len(set(values)) != len(values):
        raise ValueError(f"{field} evidence IDs must be unique")
    if set(values) - known:
        raise ValueError(f"{field} references an unknown evidence span")


@dataclass(frozen=True)
class ArgumentNode:
    node_id: str
    claim_id: str
    roles: tuple[str, ...]
    evidence_span_ids: tuple[str, ...]
    attribution: str = "UNRESOLVED"
    status: str = "CANDIDATE"

    def validate(self, claim_ids: set[str], evidence_span_ids: set[str]) -> None:
        _required(self.node_id, "node_id")
        _required(self.claim_id, "claim_id")
        if self.claim_id not in claim_ids:
            raise ValueError("argument node references an unknown claim")
        if not isinstance(self.roles, tuple) or not self.roles:
            raise ValueError("argument node requires at least one role")
        if any(role not in ARGUMENT_ROLES for role in self.roles):
            raise ValueError("unsupported argument role")
        if len(set(self.roles)) != len(self.roles):
            raise ValueError("argument roles must be unique")
        if "UNRESOLVED" in self.roles and len(self.roles) != 1:
            raise ValueError("UNRESOLVED cannot be combined with a resolved argument role")
        if self.attribution not in ARGUMENT_ATTRIBUTIONS:
            raise ValueError("unsupported argument role attribution")
        if self.status != "CANDIDATE":
            raise ValueError("argument structure cannot promote candidates")
        _validate_evidence(self.evidence_span_ids, evidence_span_ids, "argument node")


@dataclass(frozen=True)
class ArgumentLink:
    link_id: str
    source_claim_id: str
    target_claim_id: str
    link_kind: str
    evidence_span_ids: tuple[str, ...]
    status: str = "CANDIDATE"

    def validate(self, claim_ids: set[str], evidence_span_ids: set[str]) -> None:
        for name, value in (("link_id", self.link_id),
                            ("source_claim_id", self.source_claim_id),
                            ("target_claim_id", self.target_claim_id)):
            _required(value, name)
        if self.source_claim_id == self.target_claim_id:
            raise ValueError("argument link cannot be a self-reference")
        if self.source_claim_id not in claim_ids or self.target_claim_id not in claim_ids:
            raise ValueError("argument link references an unknown claim")
        if self.link_kind not in ARGUMENT_LINK_KINDS:
            raise ValueError("unsupported argument link kind")
        if self.status != "CANDIDATE":
            raise ValueError("argument structure cannot promote candidates")
        _validate_evidence(self.evidence_span_ids, evidence_span_ids, "argument link")


@dataclass(frozen=True)
class ArgumentStructure:
    nodes: tuple[ArgumentNode, ...] = ()
    links: tuple[ArgumentLink, ...] = ()

    def validate(self, claim_ids: set[str], evidence_span_ids: set[str]) -> None:
        if not isinstance(self.nodes, tuple) or not isinstance(self.links, tuple):
            raise ValueError("argument nodes and links must be tuples")
        node_ids: set[str] = set()
        node_claims: set[str] = set()
        for node in self.nodes:
            if not isinstance(node, ArgumentNode):
                raise ValueError("argument nodes must contain ArgumentNode values")
            node.validate(claim_ids, evidence_span_ids)
            if node.node_id in node_ids:
                raise ValueError("duplicate argument node ID")
            if node.claim_id in node_claims:
                raise ValueError("each claim may have only one argument node")
            node_ids.add(node.node_id)
            node_claims.add(node.claim_id)
        link_ids: set[str] = set()
        edges: set[tuple[str, str, str]] = set()
        for link in self.links:
            if not isinstance(link, ArgumentLink):
                raise ValueError("argument links must contain ArgumentLink values")
            link.validate(node_claims, evidence_span_ids)
            if link.link_id in link_ids:
                raise ValueError("duplicate argument link ID")
            edge = (link.source_claim_id, link.link_kind, link.target_claim_id)
            if edge in edges:
                raise ValueError("duplicate directed argument link")
            link_ids.add(link.link_id)
            edges.add(edge)

    def to_dict(self) -> dict:
        return {"nodes": [asdict(node) for node in self.nodes],
                "links": [asdict(link) for link in self.links]}
