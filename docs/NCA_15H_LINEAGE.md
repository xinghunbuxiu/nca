# NCA-1.5h — Evidence Lineage and Source-Origin Diversity

## Research question

When several publishers repeat the same claim, can NCA avoid treating every publisher as a new independent origin?

A valid signature proves that a key signed an envelope. It does not show whether the signer observed the claim, copied it, or derived it from another source. This milestone models declared evidence ancestry separately from cryptographic authentication.

## Decomposition

1. Represent each evidence item with a stable evidence ID, publisher/source ID, claim ID, evidence kind, and parent evidence IDs.
2. Distinguish direct observations, copies, and derivations.
3. Validate references, copy-claim consistency, duplicate IDs, and acyclic ancestry.
4. Trace every target-claim item to its declared observation roots.
5. Deduplicate roots by source identity, so copies and repeated records from one source do not inflate origin diversity.
6. Compare naive publisher counts with lineage-aware origin-source counts.
7. Preserve an explicit statement that declared origin diversity is not proof of real-world independence.

## Model

```text
OBSERVATION: a declared origin; has no parents
UNKNOWN:     ancestry was not supplied or cannot be established; has no parents
COPY:        repeats the same claim; must reference one or more parent records
DERIVATION:  produces a claim from one or more parent records; inherits their origin roots

A -> B(copy) -> C(copy)       origin sources = {A}
A -> B(copy), C(observation)  origin sources = {A, C}
A + B -> C(copy)              origin sources = {A, B}
```

Implementation: `nca/lineage.py`.

- `EvidenceRecord`: evidence_id, source_id, claim_id, kind, parent_ids.
- `validate_lineage()`: validates identity fields, kind/edge rules, parent existence, copy claim consistency, duplicate IDs, and graph acyclicity.
- `analyze_claim()`: traces roots recursively and returns publisher count, origin-source count, origin IDs, and a conservative status.
- Statuses: `NO_EVIDENCE`, `SINGLE_ORIGIN`, `MULTIPLE_DECLARED_ORIGINS`, `INCOMPLETE_LINEAGE`.
- `UNKNOWN` records contribute no declared origin. Copies/derivations whose ancestry includes UNKNOWN remain `INCOMPLETE_LINEAGE`; known roots may still be shown, but unknown ancestry is not counted as a new source.
- Malformed graphs raise `LineageError`.
- `independence_proven` is deliberately always false. The result describes declared lineage, not verified epistemic independence.

## Evaluation protocol

Corpus: `data/nca_1_5h_lineage_cases.jsonl`, 19 authored deterministic cases.

Coverage includes:
- one origin and one-hop/transitive copies;
- multiple declared observation roots;
- copy plus a second declared observation;
- derivation from a premise;
- multi-parent copies;
- repeated records from the same source;
- unrelated claims;
- no evidence and explicitly unknown ancestry (including copies whose parent ancestry is unknown);
- missing parents, cycles, claim mismatch, and duplicate IDs;
- multiple declared roots copied through further publishers.

Run:

```bash
python -m unittest tests.test_lineage tests.test_lineage_evaluation -v
python -m experiments.evaluate_lineage
```

CI uploads `experiments/results/nca_1_5h_lineage.json` as `nca-1-5h-lineage-results`.

## Interpretation rules

- Publisher count is not an evidence count and is not an independence count.
- A copy or derivation does not add a new root source; it inherits its parents' declared roots.
- Repeated observations from the same source are deduplicated at source level.
- Multiple roots are labeled `MULTIPLE_DECLARED_ORIGINS`, never “independent confirmed”.
- Missing lineage cannot safely be interpreted as proof that no copying occurred. Use `UNKNOWN` when the source cannot provide a verifiable ancestry declaration; do not label it `OBSERVATION` by default.
- The claim ID is supplied by the caller. This milestone does not normalize paraphrases, discover semantic equivalence, or determine whether two claims are the same fact.
- The model does not authenticate source IDs or validate that an observation was actually made.

## Security and epistemic limitations

1. **Self-reported lineage:** a publisher can omit a parent and falsely label a copied claim as a fresh observation.
2. **Identity:** source IDs need an external trusted registry. Ed25519 signatures authenticate key control, not the real-world identity or honesty of a source.
3. **Semantic duplication:** paraphrases, translations, and subtly altered claims are not automatically matched.
4. **Independent observation:** two separate publishers can share an undisclosed upstream dependency. A graph cannot reveal a dependency that was never declared.
5. **No truth inference:** more origin sources do not guarantee truth. This module only summarizes declared ancestry.
6. **No FactMemory integration:** lineage is an isolated research module and does not change fact ingestion or inference.

## Decision

Do not convert origin-source counts into a probability or confidence score. Keep lineage as an inspectable evidence-structure signal. Before integrating it into fact memory, test missing/forged lineage, semantic duplicate detection, and independently witnessed observation records.

## Child-friendly learning-story seed

Three school libraries each publish the same fact card. Library B copied A's card; Library C copied B. The cards have three library names, but their family tree leads back to one original observation. A fourth library performs its own observation and records it separately.

Animation: original card A → copy B → copy C; separate observation D; the main librarian traces arrows back to roots instead of counting library stamps.

Question: “If three libraries repeat the same sentence, does that mean three people independently checked it?” The library-tree analogy teaches ancestry, not a guarantee that a real observation was honest or independent.


## Final CI evidence

GitHub Actions Run #128 succeeded on final handoff HEAD `5c0d82142bb8c43104faf049a82ecbceba1f401a`: https://github.com/xinghunbuxiu/nca/actions/runs/46641064443.

- Full test suite: 153 tests passed.
- Lineage corpus: 19/19 authored cases passed.
- Naive publisher count exceeded traced declared origin count in 5 valid cases.
- Three cases report `INCOMPLETE_LINEAGE`; unknown ancestry is not promoted to an origin.
- Zero cases claim that real-world independence has been proven.
- CI artifact: `nca-1-5h-lineage-results`, ID `15485597113`.

These results validate only the declared-lineage mechanism on this small authored corpus.
