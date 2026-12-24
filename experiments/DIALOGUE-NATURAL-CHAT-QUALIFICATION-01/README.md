# DIALOGUE-NATURAL-CHAT-QUALIFICATION-01 — preregistered evaluation protocol

**Status: protocol only; no natural-language performance claim.**  
**Data status: BLOCKED pending lawful, documented, independently reviewed natural-dialogue data.**

## Objective

Determine whether the bounded dialogue system can sustain ordinary multi-turn conversation beyond exact command templates. This protocol separates conversational usability from language understanding and fluent surface generation.

## Evaluation units

A unit is a complete conversation episode with its original turn order and unmodified user wording. Each episode must preserve provenance, collection conditions, language variety, consent/licence basis, and any preprocessing. Do not synthesize or paraphrase user turns to fill missing coverage.

Required strata, reported separately:

1. Context carry-over: follow-up questions whose referents depend on earlier turns.
2. Topic transitions: explicit and naturally phrased topic changes, including return to a previous topic.
3. Corrections: user corrections that replace earlier assertions, plus additions that must not be mistaken for corrections.
4. Ambiguity: multiple plausible antecedents or topic candidates where clarification is expected.
5. Unknowns: questions unsupported by the episode's evidence, where abstention is expected.
6. Mixed dialogue acts: statements, requests, questions, confirmations, and repair turns in the same episode.

## Annotation contract

Two independent annotators label each eligible turn without seeing system output. A third adjudicator resolves disagreements. Preserve the original text and record:

- episode_id and turn_index;
- dialogue act, with UNSURE permitted;
- referenced turn(s), or UNRESOLVED;
- active topic(s), or UNRESOLVED;
- whether the turn asserts, corrects, supplements, negates, or merely queries a proposition;
- evidence span(s) in prior user turns;
- expected system action: answer from evidence, ask clarification, preserve as unresolved, or abstain;
- adjudication status and rationale.

Do not force a single topic or referent when the annotators cannot support one from the transcript.

## Primary endpoints

Report per-stratum and macro-averaged:

- reference resolution precision/recall;
- correct clarification rate on ambiguous cases;
- unsupported-answer rate on evidence-absent cases;
- correction target precision and unintended-revision rate;
- topic-state recovery accuracy after a topic switch;
- raw-input preservation and evidence provenance integrity.

A response is not correct merely because it sounds natural. Every factual answer must be traceable to the episode's available evidence or explicitly marked as unknown/inference.

## Controls and leakage prevention

- Freeze the episode split before tuning; split by conversation/source, never by individual turn.
- Keep annotator labels hidden from implementation and tuning until the evaluation build is frozen.
- Deduplicate near-identical episodes across splits.
- Record exclusions and missing strata; do not silently replace them.
- Report confidence intervals and denominators, not percentages alone.
- Publish exploratory analyses separately from preregistered primary endpoints.
- Do not claim general conversational competence from a small or domain-specific sample.

## Admission gate

No corpus may be downloaded, processed, or added until its licence/terms, consent basis, privacy constraints, permitted research use, redistribution limits, and preprocessing rules have been reviewed and recorded. If these cannot be established, keep the data blocked and use no substitute synthetic benchmark to claim natural-language performance.

## Current implementation boundary

Existing tests establish deterministic behavior for explicit, narrow forms and snapshot integrity. They do not establish natural reference resolution, implicit topic inference, pragmatic competence, or normal-chat parity. This protocol is intended to make the next evidence step measurable without overstating current capability.


## Implementation trace added after protocol freeze

The dialogue runtime now attaches a separate `dialogue_act_trace` to each response. The cue extractor reports exact matched spans and rule identifiers for question, correction, supplement, negation, request, uncertainty, reported-speech, and acknowledgement cues. It preserves overlapping labels rather than selecting a single act, and explicitly labels its output as surface cues rather than adjudicated semantic acts.

This is an instrumentation layer, not a capability claim. It does not resolve pragmatic intent, infer omitted speech acts, or establish correctness against human annotation. Evaluation must compare these traces with the blinded annotation protocol above; rules must not be tuned against held-out labels.

## Evidence-relation instrumentation

A follow-up trace now separates cue detection from relation resolution. A surface
CORRECTION cue is linked to a prior proposition only when the existing explicit
correction resolver returns one complete, evidence-backed target. Ambiguous targets
remain candidate sets; incomplete corrections remain unresolved; cue presence alone
never creates a correction edge. The link records the target source and original
evidence span, and is exposed separately as `dialogue_act_relations`.

This remains deterministic instrumentation over the bounded resolver grammar. It
does not establish that the cue was pragmatically intended as a correction, and it
does not measure natural-language accuracy. Natural-dialogue qualification remains
BLOCKED until the admission gate and blinded annotation protocol are satisfied.


## Cross-turn repair trace

The bounded dialogue runtime now supports a two-turn repair pattern: an explicit
correction cue without a replacement can remain pending, and a later complete
proposition is matched against active facts by exact subject and relation. A
revision is created only when exactly one active predecessor differs in object or
polarity. Multiple candidates and missing targets remain unresolved; the system
does not choose by recency. The pending cue is snapshot-persistent and bound to its
immutable user-turn text. A resolved repair trace links three distinct evidence
locations: cue turn, superseded proposition source, and replacement turn.

This is a narrow deterministic mechanism, not general pragmatic inference. It
does not resolve omitted targets when the exact subject/relation match is ambiguous,
and it makes no natural-dialogue performance claim. Qualification remains BLOCKED
pending lawful natural-dialogue data and blinded adjudication.
