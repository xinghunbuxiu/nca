# NCA-1.5c — Copula boundaries and context requirements

## Question

Can a deterministic parser distinguish property-shaped predicates, nominal copulas, negative nominal copulas, and explicit relation phrases without treating every occurrence of 是 as the same relation?

## Competing strategies

- A — current parser gate: run the existing NCA-1.5b intent gate and fact templates unchanged.
- B — bounded surface policy: recognize a terminal 的 predicate as a property candidate; classify nominal positive/negative copulas as requiring context; give explicit relation phrases precedence over substring-level copula detection.

The candidate is an isolated assessment module. It does not change fact ingestion or parser behavior.

## Corpus and protocol

The 24 project-authored examples in data/nca_1_5c_copula_corpus.jsonl are split evenly into 12 train and 12 held-out test rows. They cover properties, class membership, identity/role statements, negative nominal copulas, and explicit relation overlap. No NCA-1.5a/1.5b held-out sentence is reused.

Run: python -m experiments.evaluate_copula_boundaries

## Interpretation boundary

A terminal 的 pattern is only a property-shaped surface heuristic; it does not prove that the predicate is an adjective or that the statement is true. “苹果是水果” can express class membership, while “晨星是金星” can express identity. Their surface forms alone do not reliably determine the intended semantic relation. The candidate therefore returns NEEDS_CONTEXT rather than inventing a relation.

This experiment evaluates parser decisions, not world knowledge, truth, general Chinese understanding, or inference. It does not establish that all property phrases end in 的 or that nominal copulas can never be resolved with context.

## Next

If the bounded policy remains better on the independent test split, study context resolution using explicit typed evidence. Do not automatically promote the surface classifier into fact memory.
