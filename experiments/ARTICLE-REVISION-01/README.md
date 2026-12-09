# Cross-article evidence revision experiment 01

## Objective

Exercise the cognitive revision loop across an existing claim and one or more
new articles: source-bound evidence intake, explicit relation assessment,
provenance grouping, policy-mediated revision, and an immutable revision link.

## Contract

1. The initial claim is a candidate, never a fact.
2. Each new article contributes an exact source excerpt with UTF-8 SHA-256 and
   Python string code-point half-open offsets.
3. An injected assessor proposes one of SUPPORTS, COUNTERS, QUALIFIES,
   IRRELEVANT, or UNRESOLVED. Its output is a candidate assessment.
4. An injected revision policy receives all candidate relation assessments
   alongside the source-bound evidence and provenance groups, then explicitly
   chooses MAINTAIN, REFINE, SUSPEND, or RETRACT. Assessments are not discarded
   before revision. The policy is not a truth oracle.
5. Provenance roots group related evidence. Different roots do not prove
   independence; shared roots must not be counted as independent confirmation.
6. The output retains the source manifest, assessment rationale, revision
   digest chain, and an explicit truth_verified=false marker.

## Deterministic test fixture

The test fixture begins with “所有样本均满足条件甲” and supplies a
source-bound counterexample. A deterministic fixture assessor labels it
COUNTERS and a fixture policy narrows the proposition. This verifies orchestration
and invariants only; it is not a language-understanding benchmark.

## Run

```bash
python -m unittest tests.test_article_revision_experiment -v
```

## Limitations

No production model provider is connected. No independent human adjudication
has been performed. Passing these tests does not demonstrate that NCA can
semantically classify arbitrary articles or determine truth.
