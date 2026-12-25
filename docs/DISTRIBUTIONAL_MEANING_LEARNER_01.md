# Distributional Meaning Learner 02 — Offset-aware Context

Status: executable wider-window distributional baseline. Not sentence understanding.

## Change

Each candidate occurrence contributes character features at offsets 1 through a configurable radius (default 3), separately on the left and right. PPMI and cosine similarity remain unchanged. Offset-specific features preserve some local order and distance information discarded by the immediate-neighbor representation.

## What this tests

Whether wider offset-specific character contexts alter learned distributional neighborhoods. The learner receives raw observations and candidate surfaces, but no semantic labels.

## Limits

A wider window is not word-sense disambiguation. All occurrences of a surface are still aggregated into one vector, so polysemous usages remain collapsed. Distributional similarity is not synonymy: antonyms and role-reversed expressions may share contexts. Character windows do not identify predicate-argument structure and do not yield sentence meaning or normal dialogue competence.

The authored fixture is a smoke test only, not natural-language evidence. The next meaningful experiment is occurrence-level context representation and unsupervised grouping of usages, followed by held-out evaluation on independently sourced, rights-cleared natural text. This change does not authorize downloading any corpus.
