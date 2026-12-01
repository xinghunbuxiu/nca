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


## Measured results (Actions Run #79)

On 24 original examples (12 train, 12 held-out test), the current parser matched 22/24 expected actions (0.9167 accuracy): 12/12 train and 10/12 test. Its two held-out false acceptances were “苹果不是蔬菜。” and “北京是中国的首都。”.

The isolated candidate surface policy matched 24/24 predeclared actions (1.0): 12/12 train and 12/12 test. It returns context-needed states for nominal positive/negative copulas, recognizes a terminal 的 predicate only as a property-shaped candidate, and delegates explicit relation phrases to the existing parser.

This is a small, authored, mechanism-aligned contrast set. The score is agreement with the corpus action labels, not evidence of general Chinese semantic understanding or truth validation. The candidate is not integrated into fact ingestion.
