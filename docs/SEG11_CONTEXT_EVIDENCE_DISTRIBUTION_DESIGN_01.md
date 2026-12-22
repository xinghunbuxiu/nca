# SEG-11 Context Evidence Distribution — Design 01

## Question

When a candidate is observed across multiple contexts, how should context-local support be reported without multiplying the same event lineage into false independent evidence?

## Method

- Resolve the event-lineage DAG once over the complete occurrence archive.
- Project candidate/event evidence into each context using that global resolution.
- Report context-local occurrence and unique-event counts separately from inherited supporting root events.
- Keep direct root-event presence separate from inherited root support.
- Count each root event once in the candidate-wide union, even when it supports observations in several contexts.
- Keep source-node identity ambiguity separate from source diversity.
- Preserve all raw occurrence rows and event/context provenance.

## Required distinctions

1. **Direct root in context:** a root event has an occurrence in that context.
2. **Inherited root support in context:** a derived event occurs there and resolves to a root that may have originated elsewhere.
3. **Repeated root across contexts:** the same root supports multiple context views but remains one global independent root.
4. **Independent events from one source:** multiple root events remain distinct events even if their source node is the same; source diversity remains one.
5. **Unresolved lineage:** missing parent references remain unresolved and never become fabricated roots.

## Claim boundary

This is a provenance and evidence-accounting audit. It does not establish segmentation correctness, semantic equivalence, wordhood, or cross-context linguistic generalization. All current fixtures are project-authored synthetic data; P2 natural-corpus qualification remains blocked.
