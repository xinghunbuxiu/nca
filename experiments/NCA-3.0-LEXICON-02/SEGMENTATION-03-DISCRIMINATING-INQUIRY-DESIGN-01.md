# SEGMENTATION-03 Discriminating Inquiry Design 01

Date: 2026-12-05
Status: DESIGN FROZEN FOR IMPLEMENTATION

## 1. Why this experiment is next

The maximum-overlap policy can choose an unresolved occurrence and avoid asking it twice. It does not establish that the chosen question is informative. The existing multi-turn fixture resolves three candidate occurrences after three synthetic answers, but that result is partly a consequence of asking each candidate separately. It is not evidence that the learner knows how to formulate a discriminating question.

The next experiment isolates one question:

**Can a learner ask about the distinction between competing segmentation hypotheses, rather than merely asking whether one substring is a unit?**

Do not change the candidate proposer, feedback ledger, revision journal, occurrence decision engine, or final-heldout access policy in this experiment.

## 2. Competing inquiry strategies

All strategies receive exactly the same public state: raw observation text, registered overlapping candidate occurrences, occurrence-scoped evidence, prior committed inquiries, and opaque identifiers.

### S0 — No inquiry

Never ask. Preserve UNKNOWN / unresolved states. This is the abstention baseline.

### S1 — Candidate-local binary inquiry (existing baseline)

Ask whether one exact candidate span is one reusable expression in this occurrence. Response vocabulary remains UNIT_HERE / NOT_UNIT_HERE / UNSURE. The repeat guard is mandatory.

### S2 — Contrastive segmentation inquiry (new strategy)

When a region has a finite set of overlapping candidate hypotheses, construct a question that contrasts the competing local interpretations. The question must identify the exact observation and region, and list explicit alternative hypotheses as span sets, for example:

- H1: [2,5) is one unit
- H2: [2,4) and [4,6) are two adjacent units
- H3: no proposed segmentation is currently supported

The learner may ask this only when each alternative is grounded in registered candidate occurrences and their evidence. It must not invent a boundary or candidate span. If the alternatives are incomplete, overlapping in an invalid way, or not distinguishable from available evidence, it must abstain.

The response is an evidence event scoped to the exact region and exact inquiry digest. It is not a global dictionary assertion. A teacher may answer UNSURE or return a conflict; neither may be silently converted into a preferred hypothesis.

## 3. Separation of learner and evaluator

The learner process receives no gold spans, target segmentation, hidden concept IDs, family/split metadata, teacher answer map, or fixture-generation rules.

A trusted evaluator/teacher fixture retains the hidden answer mapping. The learner commits the complete inquiry and digest before the teacher response is made available. The teacher response must identify the exact inquiry ID and digest.

The evaluator may use hidden labels only to score question discrimination and answer correctness. It must return aggregate metrics only. This is process-level protocol separation, not an OS security sandbox; do not claim protection against hostile same-UID code.

## 4. Controlled fixture requirements

Create a new fixture version or a clearly isolated fixture namespace; do not mutate prior fixture versions.

It must include:
- a region with exactly two valid competing segmentations;
- a region with three alternatives, including a no-supported-candidate alternative;
- a region where candidate inventory is incomplete, requiring abstention;
- a context-dependent surface that is valid in one occurrence and invalid in another;
- an ambiguous region where a teacher legitimately answers UNSURE;
- a conflicting-response case;
- a near-duplicate context that must not leak the answer;
- a no-overlap case where neither S1 nor S2 should ask.

Train/validation/final-heldout observation IDs and context families remain disjoint. Final-heldout stays sealed until the learner and question protocol are frozen. Initial development and tuning use training and validation only.

## 5. Metrics

Report S0, S1, and S2 separately:
- valid inquiry rate;
- question-grounding validity (all alternatives backed by registered evidence);
- hidden-answer discrimination accuracy;
- expected uncertainty reduction per answer;
- number of teacher interactions to reach a decisive local result;
- unnecessary inquiry rate;
- duplicate inquiry rate;
- correct abstention rate on incomplete/ambiguous regions;
- false certainty rate after UNSURE or conflict;
- cross-context contamination count;
- checkpoint/replay identity;
- malformed or stale inquiry rejection.

A strategy is not better merely because it asks more questions or reaches a decisive state by consuming an oracle answer. Report both interaction cost and accuracy. An answer that is synthetic and evaluator-provided must be labelled as such.

## 6. Adversarial controls

- Reorder observations and candidate insertion order; selected inquiry and metrics must remain stable where the public evidence is identical.
- Reorder opaque IDs consistently; no semantic answer may be encoded in identifier spelling or ordering.
- Permute teacher response arrival order where protocol allows; reject invalid sequence or mismatched inquiry bindings.
- Duplicate a prior inquiry; the repeat guard must abstain or reject it.
- Change one candidate span while keeping the surface string; stale evidence must not validate the changed span.
- Remove one alternative's evidence; S2 must reject the contrastive question.
- Provide UNSURE and contradictory responses; uncertainty/conflict must remain explicit.
- Present a same-surface occurrence in another context; no answer may transfer automatically.
- Corrupt inquiry/response digests and checkpoints; restore must fail closed.

## 7. Acceptance gates

1. Schema and evidence-grounding tests pass.
2. Learner/evaluator payload boundary passes canary and hidden-field probes.
3. S0/S1/S2 run on the same validation fixture.
4. S2 demonstrates no invalid or unsupported alternative and no false certainty after UNSURE/conflict.
5. S2 must improve either discrimination per interaction or interaction cost at equal accuracy versus S1; otherwise retain S1 and archive S2 as a negative result.
6. Final-heldout remains sealed until all implementation and strategy choices are frozen.

## 8. Explicit non-claims

Even a successful S2 result would show only that a deterministic inquiry strategy can select among a small, controlled set of explicitly represented segmentation hypotheses using synthetic teacher feedback. It would not establish natural-language question understanding, autonomous semantic learning, open-vocabulary segmentation, lexical grounding, or general intelligence.

The experiment must preserve all failures and prior baselines. No prior experiment is overwritten.
