# NCA Article Annotation and Adjudication Protocol v1.0

Status: protocol specification. The current six-case article fixture is still
`DRAFT_REQUIRES_INDEPENDENT_REVIEW`; this document does not upgrade it.

## Purpose

Create a small, auditable gold set for evaluating source-grounded article
interpretation. The benchmark measures annotation agreement on observable
text, not objective truth. A claim may be false in the world and still be
correctly annotated as something the author asserted.

## Separation of roles

1. **Annotator A and annotator B** receive the same source text and annotation
   guide independently. They must not see each other's records, model outputs,
   predictions, or benchmark scores before submitting a locked record.
2. Each annotator records all material claims, exact evidence offsets, claim
   frames, uncertainty, scope, and argument roles/links. Omissions are explicit
   only when the annotation interface supports an explicit no-claim decision;
   do not silently convert an empty result into a negative label.
3. **Adjudicator C** receives the source and both locked records, resolves each
   disagreement, records a rationale tied to source offsets, and produces the
   final annotation. C must be a different person/account from A and B.
4. Preserve all three records unchanged. Corrections create new versions and
   new digests; never overwrite the original annotation evidence.

## Source and evidence rules

- Use Python string indices over Unicode code points, with half-open intervals
  `[start, end)`. The exact substring must be recoverable from the source.
- Store SHA-256 of the exact UTF-8 source text. A changed source is a new case
  version, not an annotation edit.
- Each claim must cite the smallest source span that supports its frame. If a
  claim requires multiple non-contiguous spans, preserve each span separately.
- Do not infer causal language from correlation. Preserve negation, modality,
  conditionality, population scope, time scope, and quantitative qualifiers.
- Distinguish the author's stated position from an interpreter's inference.
  If attribution cannot be resolved from the text, use `UNRESOLVED`.
- Evidence that a statement exists is not evidence that the statement is true.

## Argument annotation rules

- A claim may have one argument node with one or more roles. Use only the
  vocabulary in `nca/article_argument_structure.py`.
- `THESIS` identifies the main conclusion advanced by the author;
  `PREMISE` identifies a reason offered for a conclusion;
  `SUPPORTING_EVIDENCE` identifies data/examples used in support;
  `COUNTERARGUMENT` identifies an opposing position;
  `REBUTTAL` identifies a response that challenges an objection;
  `QUALIFICATION` limits the force or scope of a claim;
  `INTERMEDIATE_CONCLUSION` is a conclusion that also functions as a reason.
- Use `UNRESOLVED` alone when a role cannot be assigned confidently. Do not
  force every claim into a rhetorical role.
- Create a directed `SUPPORTS`, `ATTACKS`, `QUALIFIES`, or `RESPONDS_TO`
  link only when the text supports that relationship. Record evidence for the
  link itself, not merely evidence that both endpoint claims occur.
- Do not add a link just because two claims are adjacent or topically related.
  Generic semantic relations and argument links are separate annotations.

## Adjudication

- Compare claim segmentation first, then frame fields and evidence spans, then
  attribution, argument roles, and directed links.
- Resolve each disagreement against the source, not by majority vote or by
  preferring a more fluent interpretation.
- A final label must have a source-grounded rationale. If the source cannot
  settle a material disagreement, retain `UNRESOLVED` or exclude the case from
  the qualified subset; do not invent certainty.
- Record unresolved issues and excluded cases explicitly. Only cases with a
  completed adjudication record may appear in the qualified subset.
- Keep a change log whenever a previously adjudicated label is revised.

## Admission manifest

A benchmark package may set `annotation_status: "ADJUDICATED"` only when it
contains an `annotation_review` manifest with:

- `protocol_version: "1.0"`;
- exactly two distinct annotator identities, each with a distinct immutable
  record ID and a lowercase SHA-256 digest;
- a separate adjudicator identity and an immutable adjudication record ID and
  digest;
- `reviewed_case_ids` covering every case in that benchmark version.

The runtime gate `score_reviewed_article_benchmark` validates this manifest
shape and coverage. It does not fetch or authenticate external records, prove
reviewer independence, or validate human judgement. A project owner must retain
the referenced records and perform the process above. Manifest validity alone
is not evidence of annotation quality.

## Qualification and reporting

- Keep draft, adjudicated, and excluded cases in distinct versioned sets.
- Do not train or prompt the evaluated model with the held-out gold labels.
- Freeze the benchmark version before comparing model versions.
- Report claim, evidence, relation, argument-role, and argument-link metrics
  separately. Report abstention, errors, and excluded-case counts.
- Preserve per-case failures and all benchmark revisions. Do not publish a
  single aggregate score without sample size and annotation status.
- A six-case pilot is suitable for pipeline validation only, not broad claims
  about cognition or generalization.

## Current status

No human review records are present in this repository change. The existing
six-case fixture remains draft. This protocol and the admission gate make the
review process auditable; they do not substitute for carrying it out.
