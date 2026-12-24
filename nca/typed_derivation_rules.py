"""Semantic validators for typed FACT/DERIVATION premises."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Iterable

@dataclass(frozen=True)
class ResolvedPremise:
    kind: str
    claim: dict
    identity: tuple

def _valid_claim(c):
    return (isinstance(c, dict) and set(c) == {"subject","relation","object","polarity"}
            and all(isinstance(c[k], str) and c[k].strip() for k in ("subject","relation","object"))
            and isinstance(c["polarity"], bool))

def _is_a_transitivity(conclusion, premises):
    if len(premises) < 2 or conclusion["relation"] != "IS_A" or not conclusion["polarity"]:
        return False
    cs = [p.claim for p in premises]
    return (all(c["relation"] == "IS_A" and c["polarity"] for c in cs)
            and cs[0]["subject"] == conclusion["subject"]
            and cs[-1]["object"] == conclusion["object"]
            and all(a["object"] == b["subject"] for a,b in zip(cs,cs[1:]))
            and len({cs[0]["subject"], *(c["object"] for c in cs)}) == len(cs)+1)

def _inherits_requirement(conclusion, premises):
    if len(premises) < 2 or conclusion["relation"] != "REQUIRES" or not conclusion["polarity"]:
        return False
    cs = [p.claim for p in premises]
    path, req = cs[:-1], cs[-1]
    return (all(c["relation"] == "IS_A" and c["polarity"] for c in path)
            and all(a["object"] == b["subject"] for a,b in zip(path,path[1:]))
            and path[0]["subject"] == conclusion["subject"]
            and path[-1]["object"] == req["subject"]
            and req["relation"] == "REQUIRES" and req["polarity"]
            and req["object"] == conclusion["object"]
            and len({path[0]["subject"], *(c["object"] for c in path)}) == len(path)+1)

@dataclass(frozen=True)
class TypedRule:
    rule_id: str
    version: str
    validator_id: str
    validator: Callable

class TypedRuleRegistry:
    def __init__(self, rules: Iterable[TypedRule]):
        self._rules = {}
        for rule in rules:
            if (not isinstance(rule, TypedRule) or not all(isinstance(x,str) and x.strip()
                    for x in (rule.rule_id,rule.version,rule.validator_id))
                    or not callable(rule.validator)):
                raise ValueError("invalid typed rule")
            key=(rule.rule_id,rule.version)
            if key in self._rules: raise ValueError("duplicate typed rule")
            self._rules[key]=rule
    def validate(self, rule_id, version, conclusion, premises):
        if not _valid_claim(conclusion): return False
        ps=tuple(premises)
        if not ps or any(not isinstance(p,ResolvedPremise) or p.kind not in {"FACT","DERIVATION"}
                         or not _valid_claim(p.claim) for p in ps): return False
        rule=self._rules.get((rule_id,version))
        return bool(rule and rule.validator(conclusion,ps))

TYPED_RULE_REGISTRY=TypedRuleRegistry((
    TypedRule("IS_A_TRANSITIVITY","1","typed-acyclic-is-a-path-v1",_is_a_transitivity),
    TypedRule("IS_A_INHERITS_REQUIRES","1","typed-is-a-path-inherits-requires-v1",_inherits_requirement),
))
