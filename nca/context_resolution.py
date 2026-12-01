"""Resolve nominal copulas only when explicit typed context supports a relation.

This is a deterministic evidence gate, not a language understanding system.
"""
from dataclasses import dataclass
from typing import Iterable

@dataclass(frozen=True)
class EntityTypeEvidence:
    entity: str
    entity_type: str
    source: str

@dataclass(frozen=True)
class IdentityEvidence:
    left: str
    right: str
    source: str

@dataclass(frozen=True)
class RoleEvidence:
    subject: str
    predicate: str
    object: str
    relation: str
    source: str

@dataclass(frozen=True)
class Resolution:
    status: str
    relation: str | None
    evidence: tuple[str, ...]
    reason: str

def resolve_nominal_copula(
    subject: str,
    predicate: str,
    entity_types: Iterable[EntityTypeEvidence] = (),
    identities: Iterable[IdentityEvidence] = (),
    roles: Iterable[RoleEvidence] = (),
) -> Resolution:
    """Resolve X是Y using exact, supplied evidence; never infer missing evidence."""
    subject, predicate = subject.strip(), predicate.strip()
    if not subject or not predicate:
        raise ValueError("subject and predicate must be non-empty")
    types = tuple(entity_types)
    ids = tuple(identities)
    role_rows = tuple(roles)
    candidates: dict[str, set[str]] = {}

    subject_types = {e.entity_type for e in types if e.entity == subject}
    predicate_types = {e.entity_type for e in types if e.entity == predicate}
    if subject_types.intersection({"ENTITY", "INSTANCE"}) and "CLASS" in predicate_types:
        sources = {e.source for e in types if
                   (e.entity == subject and e.entity_type in {"ENTITY", "INSTANCE"})
                   or (e.entity == predicate and e.entity_type == "CLASS")}
        candidates.setdefault("IS_A", set()).update(sources)

    for evidence in ids:
        if ((evidence.left == subject and evidence.right == predicate)
                or (evidence.left == predicate and evidence.right == subject)):
            candidates.setdefault("IDENTITY", set()).add(evidence.source)

    for evidence in role_rows:
        if (evidence.subject == subject and evidence.predicate == predicate
                and evidence.relation and evidence.object):
            candidates.setdefault(evidence.relation, set()).add(evidence.source)

    if not candidates:
        return Resolution("NEEDS_CONTEXT", None, (), "no matching typed or relation evidence")
    if len(candidates) > 1:
        all_sources = tuple(sorted({s for sources in candidates.values() for s in sources}))
        return Resolution("CONFLICT", None, all_sources,
                          "context supports multiple incompatible relation candidates")
    relation, sources = next(iter(candidates.items()))
    return Resolution("RESOLVED", relation, tuple(sorted(sources)),
                      "relation supported by explicit context evidence")
