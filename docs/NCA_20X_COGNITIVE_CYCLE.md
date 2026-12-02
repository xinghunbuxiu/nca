# NCA-2.0x — First Integrated Symbolic Cognition Cycle

Connect existing narrow components into an auditable loop: observation, explicit parsing, evidence-backed memory, rule inference, counter-evidence, uncertainty/conflict, and persistence. This is not a general cognitive model.

Reuses `facts.py` (small Chinese grammar and sourced facts) and `inference.py` (IS_A transitivity and inherited REQUIRES). Adds a cycle boundary with append-only event records and snapshot/restore.

Child-science seed: 植物属于生物。植物需要水。树属于植物。动物属于生物。
Expected: derive 树属于生物 and 树需要水; keep 树需要土壤 UNKNOWN. Add synthetic counter-evidence 树不需要水 and expose CONFLICT rather than overwrite evidence.

Tests cover derivation, inherited requirements, UNKNOWN, counter-evidence, unsupported input, duplicate audit, persistence, and event sequence. Limitations: narrow grammar; no general rule induction from unrestricted text; no vision, causal, neural or general intelligence claim. Numeric concept clustering and supervised feature-rule learning remain separate pending a justified shared representation.
