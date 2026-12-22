# SEGMENTATION-11 Candidate Inventory Coverage — Development Run 01

**Evidence:** project-authored controlled fixture; one raw observation held constant.

## Protocol

A single raw observation containing two overlapping candidate occurrences is evaluated against four explicit inventory versions. Only the inventory changes; occurrence text, spans, event provenance, source nodes, timestamp, and context remain fixed.

The views cover:
1. A frozen inventory containing only the first candidate.
2. An expanded inventory containing both observed candidates.
3. The expanded inventory plus a candidate that has no occurrence in the fixed observation.
4. A restricted inventory containing only the second candidate.

## Interpretation boundary

- Inventory expansion may reveal a relation that the narrower inventory could not evaluate.
- Inventory restriction may suppress a relation from the evaluated graph.
- A candidate present in inventory but absent from the observation is reported as unobserved, not as negative relation evidence.
- Excluded occurrence records remain preserved in the raw observation and are explicitly listed.
- A relation delta across these views is an inventory-coverage effect, not a textual change, semantic change, or structural disappearance.
- No winner, candidate merge, or segmentation path is produced.
- Authored fixture only; no external natural-language corpus downloaded. P2 remains blocked.
