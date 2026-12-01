"""Adversarial context-resolution gate with explicit source trust and freshness."""
from dataclasses import dataclass
from typing import Iterable
from nca.context_resolution import EntityTypeEvidence, IdentityEvidence, RoleEvidence, Resolution, resolve_nominal_copula

@dataclass(frozen=True)
class SourceStatus:
    source: str
    trusted: bool
    valid_until: str | None = None

def resolve_with_policy(subject: str, predicate: str, entity_types: Iterable[EntityTypeEvidence] = (),
    identities: Iterable[IdentityEvidence] = (), roles: Iterable[RoleEvidence] = (),
    source_status: Iterable[SourceStatus] = (), as_of: str = "2026-12-01") -> Resolution:
    """Use only registered, trusted, current evidence; dates are ISO YYYY-MM-DD."""
    registry_rows=tuple(source_status); registry={x.source:x for x in registry_rows}
    if len(registry)!=len(registry_rows): raise ValueError("duplicate source status entries")
    if not subject.strip() or not predicate.strip(): raise ValueError("subject and predicate must be non-empty")
    def accepted(source):
        status=registry.get(source)
        return bool(status and status.trusted and (status.valid_until is None or status.valid_until>=as_of))
    types=tuple(x for x in entity_types if accepted(x.source))
    ids=tuple(x for x in identities if accepted(x.source))
    role_rows=tuple(x for x in roles if accepted(x.source))
    st={x.entity_type for x in types if x.entity==subject}
    pt={x.entity_type for x in types if x.entity==predicate}
    if len(st)>1 or len(pt)>1:
        src=tuple(sorted({x.source for x in types if x.entity in {subject,predicate}}))
        return Resolution("CONFLICT",None,src,"trusted current evidence assigns incompatible entity types")
    if st and not st.issubset({"ENTITY","INSTANCE"}):
        src=tuple(sorted({x.source for x in types if x.entity==subject}))
        return Resolution("CONFLICT",None,src,"subject type is incompatible with instance membership")
    if pt and pt!={"CLASS"}:
        src=tuple(sorted({x.source for x in types if x.entity==predicate}))
        return Resolution("CONFLICT",None,src,"predicate type is incompatible with a class")
    pairs={(x.relation,x.object) for x in role_rows if x.subject==subject and x.predicate==predicate and x.relation and x.object}
    if len(pairs)>1:
        src=tuple(sorted({x.source for x in role_rows if x.subject==subject and x.predicate==predicate}))
        return Resolution("CONFLICT",None,src,"trusted current role frames disagree on relation or object")
    return resolve_nominal_copula(subject,predicate,types,ids,role_rows)
