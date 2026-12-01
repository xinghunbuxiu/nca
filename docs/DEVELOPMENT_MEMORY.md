# NCA Development Memory

This document is the durable handoff record for continuing NCA across sessions. Update it whenever a meaningful design decision, implementation milestone, experiment, failure, or scope change occurs.

## Purpose

Preserve not only what was built, but how and why it was built, so a future session can resume from repository evidence rather than relying on chat history.

## Non-negotiable research boundaries

- NCA is a single cognitive core. Learning, memory, inference, planning, evaluation, and feature discovery are internal capabilities, not independent agents.
- The first research phase must not load pretrained foundation models or call external LLM APIs.
- Ordinary CPU execution and reproducible experiments are priorities.
- Distinguish facts, memories, learned rules, model parameters, and compute resources.
- Do not claim general language understanding, causal discovery, or general intelligence from narrow synthetic experiments.
- Record uncertainty, negative results, limitations, and failed approaches.
- Keep the cognitive state logically separate from the physical machine; migration and recovery are future engineering goals.
- Use lawful, clearly licensed or public-domain learning materials.

## Required record for every substantial work session

1. **Question** — What are we trying to learn or solve?
2. **Decomposition** — Break the question into small, testable subproblems.
3. **Hypotheses** — State competing explanations or expected outcomes.
4. **Decision** — Explain the selected design and rejected alternatives.
5. **Implementation** — List files, interfaces, algorithms, and commit.
6. **Experiment** — Record dataset construction, controls, commands, and test conditions.
7. **Evidence** — Record measured results and CI links; distinguish measured facts from interpretation.
8. **Failure and correction** — Preserve what failed, why, and what changed.
9. **Limitations** — State what the result does not demonstrate.
10. **Next question** — Define the next smallest useful experiment.
11. **Learning-story seed** — Give a child-friendly analogy, a visual scene, and one question for the learner.

## Session handoff protocol

At the beginning of a new work session:
1. Read `CURRENT_STATE.md`.
2. Read the latest entries in `docs/DEVELOPMENT_LOG.md`.
3. Inspect the referenced source files and latest GitHub Actions run.
4. Verify the current branch/HEAD and working status before making changes.
5. Continue from the recorded next question; do not silently replace earlier decisions.

At the end of a work session:
1. Update the development log with the actual work and evidence.
2. Update `CURRENT_STATE.md` with the latest commit, CI status, current limitations, and next task.
3. Commit the records with the implementation.
4. Never mark CI successful until the matching latest commit's workflow has completed successfully.

## Record quality rules

- Every claim about implementation must point to a file, commit, test, or run where possible.
- Separate observation, interpretation, and hypothesis.
- Preserve superseded decisions with a reason; do not erase research history.
- Keep child-facing explanations accurate. Analogies are teaching aids, not literal descriptions of the architecture.
- Do not turn a small synthetic benchmark into a broad capability claim.
