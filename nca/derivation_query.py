"""Unified exact-proposition query projection over facts and derivation lineage.

InferenceEngine remains the rule executor. This layer materializes each derived
proof into the typed graph, then exposes only ACTIVE graph nodes as admitted
lineage. It does not turn conclusions into asserted Facts or expand language
understanding beyond the bounded question parser.
"""
from __future__ import annotations

from .derivation_graph import DerivationGraph
from .facts import Fact, FactMemory
from .inference import InferenceEngine


class DerivationQueryEngine:
    """Unify direct, derived, conflict, and unknown evidence paths."""

    def __init__(self, memory: FactMemory, graph: DerivationGraph) -> None:
        if not isinstance(memory, FactMemory) or not isinstance(graph, DerivationGraph):
            raise TypeError("query engine requires FactMemory and DerivationGraph")
        self.memory = memory
        self.graph = graph

    def answer_question(self, question: str) -> dict:
        result = InferenceEngine(self.memory).answer_question(question)
        status = result["status"]
        if status == "DERIVED":
            conclusion = {
                "subject": result["subject"],
                "relation": result["relation"],
                "object": result["object"],
                "polarity": result["polarity"],
            }
            for proof in result.get("proofs", []):
                if proof.get("kind") != "DERIVED":
                    continue
                rule_id = proof.get("rule")
                parents = [Fact(**item) for item in proof.get("facts", [])]
                refs = [self.graph.fact_ref(parent) for parent in parents]
                # Repeated queries reuse the same exact lineage node.
                existing = next((node for node in self.graph.nodes
                    if node.conclusion == conclusion
                    and node.rule_id == rule_id and node.rule_version == "1"
                    and list(node.parent_refs) == refs), None)
                if existing is None:
                    self.graph.add_validated(
                        conclusion, rule_id, "1", refs, self.memory)
            admitted = self.graph.find_active_conclusions(
                self.memory, result["subject"], result["relation"],
                result["object"], result["polarity"])
            result["query_evidence"] = {
                "path": "DERIVED",
                "graph_admission": "ADMITTED" if admitted else "NOT_ADMITTED",
                "derivations": admitted,
            }
        elif status == "DIRECT":
            result["query_evidence"] = {
                "path": "DIRECT", "graph_admission": "NOT_REQUIRED",
                "derivations": [],
            }
        elif status == "CONFLICT":
            result["query_evidence"] = {
                "path": "CONFLICT", "graph_admission": "BLOCKED",
                "derivations": [],
            }
        else:
            result["query_evidence"] = {
                "path": "UNKNOWN", "graph_admission": "NONE",
                "derivations": [],
            }
        return result
