"""Small, explicit rule engine for evidence-backed compositional inference.

Only two rules are implemented:
1. IS_A is transitive.
2. REQUIRES is inherited from a known superclass through IS_A.

No statistical guessing, language-model calls, or causal inference is performed.
"""
from __future__ import annotations

from dataclasses import asdict
from collections import deque

from .facts import Fact, FactMemory


class InferenceEngine:
    """Evaluate exact propositions and return auditable proof paths."""

    def __init__(self, memory: FactMemory) -> None:
        self.memory = memory

    def _direct(self, subject: str, relation: str, obj: str) -> list[Fact]:
        return [
            fact for fact in self.memory.facts
            if fact.subject == subject
            and fact.relation == relation
            and fact.object == obj
        ]

    def _is_a_paths(self, start: str, target: str) -> list[list[Fact]]:
        """Return positive IS_A paths from start to target, avoiding cycles."""
        queue = deque([(start, [], frozenset({start}))])
        paths: list[list[Fact]] = []
        while queue:
            current, path, visited = queue.popleft()
            for fact in self.memory.facts:
                if (fact.relation != "IS_A" or not fact.polarity
                        or fact.subject != current or fact.object in visited):
                    continue
                next_path = path + [fact]
                if fact.object == target:
                    paths.append(next_path)
                else:
                    queue.append((fact.object, next_path, visited | {fact.object}))
        return paths

    def query(self, subject: str, relation: str, obj: str) -> dict:
        """Query one exact proposition; status is DIRECT, DERIVED, CONFLICT, or UNKNOWN."""
        if not subject.strip() or not relation.strip() or not obj.strip():
            raise ValueError("subject, relation, and object must be non-empty")

        direct = self._direct(subject, relation, obj)
        proofs: list[dict] = [
            {"kind": "DIRECT", "polarity": fact.polarity,
             "facts": [asdict(fact)]}
            for fact in direct
        ]

        if relation == "IS_A":
            for path in self._is_a_paths(subject, obj):
                # A one-edge path is already represented by the direct fact above.
                # Only paths with two or more edges are derived transitive proofs.
                if len(path) == 1:
                    continue
                proofs.append({
                    "kind": "DERIVED",
                    "polarity": True,
                    "facts": [asdict(fact) for fact in path],
                    "rule": "IS_A_TRANSITIVITY",
                })

        elif relation == "REQUIRES":
            # For each known superclass, inherit only an explicit REQUIRES fact.
            for candidate in self.memory.facts:
                if candidate.relation != "REQUIRES" or candidate.object != obj:
                    continue
                if not candidate.polarity:
                    continue
                for path in self._is_a_paths(subject, candidate.subject):
                    proofs.append({
                        "kind": "DERIVED",
                        "polarity": True,
                        "facts": [asdict(fact) for fact in path] + [asdict(candidate)],
                        "rule": "IS_A_INHERITS_REQUIRES",
                    })

        if not proofs:
            return {
                "status": "UNKNOWN", "subject": subject, "relation": relation,
                "object": obj, "polarity": None, "proofs": [],
            }

        polarities = {proof["polarity"] for proof in proofs}
        if len(polarities) > 1:
            status = "CONFLICT"
            polarity = None
        elif direct:
            status = "DIRECT"
            polarity = next(iter(polarities))
        else:
            status = "DERIVED"
            polarity = next(iter(polarities))

        return {
            "status": status, "subject": subject, "relation": relation,
            "object": obj, "polarity": polarity, "proofs": proofs,
        }
    def answer_question(self, question: str) -> dict:
        """Answer two explicit Chinese proposition questions without semantic guessing.

        Supported forms: '猫属于动物吗？' and '猫需要水吗？'.
        """
        import re

        text = question.strip().rstrip("？?。")
        patterns = (
            (re.compile(r"^(.+?)属于(.+?)吗$"), "IS_A"),
            (re.compile(r"^(.+?)需要(.+?)吗$"), "REQUIRES"),
        )
        for pattern, relation in patterns:
            match = pattern.fullmatch(text)
            if match:
                subject, obj = (part.strip() for part in match.groups())
                if subject and obj:
                    return self.query(subject, relation, obj)
        return {
            "status": "UNKNOWN",
            "subject": None,
            "relation": None,
            "object": None,
            "polarity": None,
            "proofs": [],
            "reason": "unsupported question form",
        }

