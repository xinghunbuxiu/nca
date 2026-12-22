# SEG-11 Context Boundary Profiles — Design 01

## Question
For a pooled raw-text candidate, do its exact immediate left/right character pairs recur across contexts, or does each context exhibit different local boundary pairs?

## Method
Use the frozen raw-text proposer to generate a pooled candidate inventory. For every occurrence, retain observation ID and exact span, then record immediate left/right codepoints (using ^ and $ at string edges). Group by context and compare exact pair sets.

## Interpretation
- A shared exact pair is evidence only of repeated local character context.
- No pair shared by all active contexts is not a negative candidate label.
- Boundary-pair overlap does not establish wordhood, semantic equivalence, or generalization.
- Preserve all occurrences and overlapping candidates. Do not choose a winner or segmentation path.

## Evidence boundary
Project-authored synthetic fixture only. No external corpus and no natural-language validity claim.

## Partial support reporting

In addition to the intersection shared by every active context, report each exact boundary pair's context support count and per-context occurrence count. This prevents a pair present in two of three contexts from being hidden by an all-context intersection. It remains descriptive surface evidence, not a label.
