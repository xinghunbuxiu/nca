# QUESTION-TO-HYPOTHESES-02 — RESULT-01

Status: implementation committed; exact-head CI pending.

The controlled fixture contains four exact context signatures for the surface candidate “苹果”. The generator is expected to produce at least two scoped structural hypotheses, retain evidence context IDs for each, reject anchors with multiple observed outcomes, and keep every hypothesis at CANDIDATE.

This experiment does not infer semantic meaning, execute a new-material test, verify truth, or demonstrate open-ended hypothesis generation.
# QUESTION-TO-HYPOTHESES-02 — RESULT-01

Status: focused Push and PR validation passed on implementation HEAD; full NCA CI tracked separately.

## Controlled result

- candidate: “苹果”
- exact context signatures: 4
- generated structural hypotheses: 4
- rejected anchor patterns with observed counterexamples: 2
- every generated hypothesis remains CANDIDATE: true
- every generated hypothesis has context evidence references: true
- semantic meaning inferred: false
- truth verified: false
- new material tested: false

## Validation

- Implementation HEAD: `7aec8429a11ea2c9c08220f3a1288b56b73ff85c`
- Dedicated Push run: `47353986257` — success; 6/6 tests and controlled runner passed.
- Dedicated PR run: `47353990847` — success; 6/6 tests and controlled runner passed.
- Full NCA PR CI run `47353991098` was still running when this result was written. Its outcome must be checked independently.

## Interpretation

This proves only that a finite, explicit structural relation grammar can instantiate multiple traceable local hypotheses from observed context pairs and reject anchors contradicted by observed outcomes. It does not prove autonomous open-ended theory formation, semantic understanding, truth verification, or generalization to new material.
