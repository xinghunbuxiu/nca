# DIALOGUE-KNOWLEDGE-REVISION-01

## Purpose

This experiment adds explicit, traceable correction handling to the bounded dialogue prototype. It distinguishes an explicit user correction from a second independent assertion that happens to disagree.

## Data model

- Raw user observations remain append-only and retain their original turn/source identifiers.
- Every parsed fact remains in the fact archive.
- A `FactRevision` links one exact previous fact to one exact replacement fact.
- A revision records subject, relation, previous/replacement object and polarity, both source turn IDs, a reason code, and a monotonic sequence.
- The active fact view excludes only the exact superseded fact key. Other facts from the same observation remain active.
- The inference engine reads the active view; audit and persistence retain the complete archive and revision chain.

## Explicit correction handling

The current narrow correction markers are:

- `不对，...`
- `更正：...`
- `纠正...`
- `应该是...`
- `准确地说...`
- `我刚才说错了...` / `刚才说错了...`
- `我前面说错了...` / `前面那个结论不准确...`

A correction is applied only when the corrected proposition parses under the existing finite grammar and exactly one active prior fact has the same subject and relation but a different object or polarity. If zero or multiple prior facts qualify, no revision is created. The input remains stored as an observation and the new parsed fact remains evidence; the system does not guess which earlier statement was intended.

An unmarked contradictory assertion is not silently treated as a correction. It remains independent evidence and can continue to produce a conflict for functional relations.

## Revision-intent categories

The parser now exposes a bounded `classify_revision_intent` diagnostic with five distinct outcomes:

- `EXPLICIT_CORRECTION`: an explicit correction marker; it may create a revision only when one prior active fact uniquely matches.
- `SUPPLEMENT`: additive framing such as `另外` or `补充`; it does not supersede prior evidence.
- `NEGATION_CONTRAST`: a bounded `不是…而是…` contrast; currently classified but not promoted to a corrected fact because the clause structure is not yet safely parsed.
- `CONTRADICTION`: a parseable assertion conflicts with a prior fact; without explicit correction framing it remains independent evidence.
- `INDEPENDENT_ASSERTION`: no correction framing or detected conflict.

These are intent diagnostics, not a claim of general Chinese discourse understanding. The contrast detector is deliberately narrow; ambiguous or unsupported constructions remain observations rather than being rewritten into facts.

## Validation cases

- Explicit correction preserves both archived facts, creates a source-linked revision, and makes only the replacement active.
- An unmarked contradiction creates no revision.
- Multiple possible prior facts prevent automatic supersession.
- Correcting one fact does not supersede a different fact from the same source turn.
- Snapshot/restore preserves the archive, revision chain, and active view.
- Existing dialogue and bounded-task tests remain part of the same CI suite.

## Limitations

This is not general natural-language correction understanding. It does not yet resolve corrections that refer to distant turns, pronouns, paraphrases, multi-clause contrast constructions (for example, `不是A而是B`), or multiple candidate facts. The current correction markers and finite fact grammar are explicit, narrow heuristics. Cross-turn wording is accepted only when it is followed by a fully parsed replacement proposition; a phrase such as “前面那个结论不准确” by itself does not identify a replacement and therefore cannot revise anything; the dialogue layer asks the user to provide the corrected proposition.

A correction is a provenance relation between assertions, not proof that the replacement is objectively true. The system records that the user explicitly revised an earlier assertion; independent verification and source trust remain separate future work.


## Explicitly named correction target (bounded prototype)

A narrow dialogue rule recognizes the form “刚才/前面 + named subject + 位置/所在地 + 说错了/不准确 + (它)应该/应当/现在位于 + object”. It resolves only when exactly one active 位于 fact exists for that exact subject. Zero candidates and multiple candidates abstain and ask for clarification. The normalized proposition is used only for the finite fact parser; evidence_override stores the complete original user wording as the replacement fact evidence, while the raw Observation remains unchanged. This does not resolve pronoun-only targets, paraphrased entities, other relations, or arbitrary distant references.

### Explicit historical-statement reference (bounded)

The dialogue layer now recognizes the narrow form
`前面关于猫的说法不对，它应该位于动物`" and resolves it
through active facts for the explicitly named subject and relation. A unique
source produces a correction linked to that source; multiple candidate sources
remain ambiguous, and no candidate remains not-found. The response exposes
`reference_kind`, `target_source`, and the exact
source evidence for audit.

This is not general discourse/coreference resolution. It does not resolve
ordinal references such as "第二条记录", vague references such as "那个结论",
or references that omit a subject. It deliberately does not guess from recency
alone.


## Structured observation-reference resolver (bounded prototype)

A separate resolver now handles two explicit reference forms without deciding truth:
- `ORDINAL`: "第二条记录/观察/输入" addresses the Nth prior user observation in insertion order.
- `ANCHORED`: "刚才那条/上一条记录" resolves only to the immediately preceding user turn's exact observation ID.

The resolver returns `UNIQUE` or `NOT_FOUND` with the observation ID, source ID, sequence, raw content, count of linked archived facts, and matching cognitive-event sequence numbers. It excludes the current reference request from ordinal indexing. The resolver does not infer which fact inside an observation is intended; a located observation may contain zero, one, or several facts. Unsupported vague references such as "那个结论" remain unresolved rather than being selected by recency.

When the user asks what the referenced record contains, the dialogue layer can replay the exact raw observation and its provenance. A missing ordinal returns NOT_FOUND rather than substituting another record. This is record retrieval, not general discourse understanding, and it does not yet execute a correction based on an ordinal reference.


## Structured fact-level references (bounded prototype)

The fact archive now has a separate FactReferenceResolver, distinct from observation lookup. An explicit ordinal such as "第二条事实/结论/知识项" is resolved against immutable append-only archive order, not the active-facts view. A result returns the archived proposition fields, exact evidence text, source ID, archive sequence, ACTIVE/SUPERSEDED state, and any linked revision IDs. Missing ordinals return NOT_FOUND; no neighboring fact is substituted.

The dialogue layer exposes this as fact_reference_resolution and can replay the selected fact and provenance when asked what it is. Lookup is read-only: it does not alter observations, facts, or revisions.

Important boundary: this first increment resolves and inspects a fact; it does not yet interpret "第二个结论不对" as permission to revise it. Ordinal-targeted correction must next require a uniquely resolved active fact, a parsed replacement with matching subject/relation, and an append-only revision link to that exact prior fact. Superseded targets, missing targets, or ambiguous replacements must abstain. This avoids silently editing the wrong fact when one observation contains several claims.


## Exact ordinal fact correction (two-stage, append-only)

A narrow two-turn path now supports requests such as `第二条事实不对`:

1. The ordinal is resolved against immutable `all_facts` archive order. Only an existing active target can become pending; missing or already superseded targets are rejected.
2. The next user assertion must parse as one supported fact and preserve the target's exact subject and relation while changing its object or polarity.
3. `CognitiveCycle.revise_exact` checks that exact archived fact is still active, appends the replacement fact, and creates a revision linked to the exact old source and evidence. No other fact is selected by recency or by global conflict matching.
4. Pending target state is included in the dialogue snapshot and survives restore. A mismatched or unparseable replacement does not alter the archive and leaves the pending target available for clarification.

This remains a finite grammar prototype. It does not support multiple replacement facts, paraphrase-based target matching, or arbitrary natural-language references. A revision records the user's correction intent; it does not independently verify truth.
