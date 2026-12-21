# SEGMENTATION-11 Unsupervised Candidate Discovery Experiment 01

Status: **PRE-REGISTERED DEVELOPMENT EXPERIMENT DESIGN — NOT P2**

Branch: `research/nca-3-0-segmentation11-adjudicator-qualification`

## Why this experiment is needed

The existing common-input adapter compares two different output objectives:

- Method A emits a greedy, non-overlapping path.
- Method B emits an overlapping inventory of statistically recurrent substrings.

Their span counts and overlap geometry are therefore not measurements of the same segmentation objective. The six-target NCA-1.5a run also produced only six single-code-point proposals and two joint abstentions. It did not discriminate longer-span discovery.

The next experiment must test a narrower claim first: **does the candidate proposer detect sequence-specific recurring substrings and reuse them in held-out contexts more often than a frequency-preserving null control?** This is a necessary diagnostic, not proof that candidates are words or other linguistic units.

## Experimental unit and frozen inputs

1. Use only raw text and opaque observation IDs as generator inputs. Do not pass fact triples, phenomenon labels, segmentation labels, POS, lemmas, dependency parses, or reviewer judgments.
2. Freeze train and target observations before running any generator. Keep IDs and source/document families disjoint across the split.
3. Keep every target, including targets with no proposals. Never replace an empty inventory with a fallback span.
4. Record exact UTF-8 source bytes, decoded text, normalization policy (default: none), Unicode code-point offset convention, canonical input digest, generator version, and all parameters.
5. Do not tune thresholds after inspecting held-out target outputs. Any tuning belongs to a separately named development split.

The current project-authored corpus may be used only as a controlled software-development input. It is not natural-source evidence and cannot satisfy P2.

## Candidate discovery condition

Run the existing SEGMENTATION-03 proposer on training observations only, with a frozen parameter set. Preserve all selected overlapping hypotheses and their source-aligned occurrences. Apply the same lexical-surface eligibility policy used by the SEG-11 adapter (Unicode letters/numbers, with combining marks after the first code point; no whitespace or punctuation).

For each candidate, retain:
- surface and code-point length;
- total occurrence count and distinct training-observation count;
- distinct left- and right-context counts;
- occurrence offsets and observation IDs;
- deterministic candidate/evidence identifiers.

Project the frozen training candidate inventory to targets without learning from target text. Report target hits, target abstentions, and candidate occurrences in previously unseen local contexts separately.

## Frequency-preserving null control

For each frozen training observation, construct deterministic null replicates by shuffling Unicode letter/number code points within each contiguous lexical run while keeping punctuation, whitespace, run lengths, and observation boundaries fixed. Use a predeclared seed list of 32 seeds. Do not shuffle across observation boundaries.

Run the identical proposer, thresholds, candidate cap, and ranking policy on every null replicate. The null control preserves each observation's character multiset and length while disrupting local order. It is a sequence-dependence control only; it is not a model of all non-linguistic processes.

Compare observed data with the null distribution on:
- number of eligible candidates retained after the configured candidate cap (the current proposer does not expose a pre-cap count);
- candidate length distribution;
- distinct-observation recurrence distribution;
- left/right context-diversity distribution;
- number of training candidates with at least one target occurrence;
- target occurrence counts and explicit no-proposal counts.

Report raw values and null median/range (and empirical tail position where defined). Do not call these values segmentation accuracy, precision, recall, F1, or linguistic validity. Do not interpret a small null tail position as proof of lexicality.

## Stability and recombination diagnostics

Use two additional descriptive checks on the frozen split:

1. **Context stability:** for each candidate projected to a target, compare its held-out left/right contexts with the contexts observed in training. Distinguish exact context reuse from a new context. Do not collapse a new context into evidence of correctness.
2. **Novel combination:** identify adjacent candidate occurrences in targets whose ordered pair was not adjacent in any training observation. Report the count and examples by opaque IDs. This tests reuse under new combinations, not semantic understanding.

All offset and occurrence checks must resolve exactly to the original target substring. Overlapping hypotheses remain present; no greedy winner is selected for these diagnostics.

## Required outputs

The runner must emit a machine-readable JSON result and a concise Markdown report containing:

- frozen input/configuration/generator digests;
- observed-run candidate inventory and per-target projection;
- all 32 null replicate summaries and aggregate null ranges;
- candidate-length, recurrence, and context-diversity strata;
- held-out context-stability and novel-combination summaries;
- explicit abstentions and failure/validation counts;
- the claim boundary stated below.

The result must be deterministic for a fixed input and seed list. Tests must cover punctuation/whitespace preservation in null generation, Unicode code-point offsets, deterministic seeds, split isolation, candidate source alignment, overlapping spans, and empty-target inventories.

## Interpretation and stop conditions

This experiment can establish only whether this particular substring proposer exhibits reproducible sequence-dependent behavior on the frozen development inputs, and how that behavior differs from a simple frequency-preserving null.

It cannot establish that any candidate is a word, morpheme, phrase, semantic unit, or psychologically real unit. It cannot establish human agreement or natural-language generalization. Synthetic or project-authored fixtures remain development evidence only.

Do not proceed to P2 or claim natural-language validity until source rights, raw-text provenance, split identity, derivative/reviewer permissions, and independent reviewer access are resolved. Do not download external corpora or contact providers as part of this experiment.

## Next implementation boundary

Implement the null generator and summary runner as a separate experiment module. Do not modify the existing proposer or blind-review protocol merely to accommodate this diagnostic. Run it first on a newly frozen, structurally diverse project-authored development fixture, with the fixture clearly labeled synthetic/authored. Only after the runner and tests are stable should the team decide whether an eligible natural-source corpus can be admitted.
