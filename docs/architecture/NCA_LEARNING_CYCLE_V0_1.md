# NCA Bounded Learning Cycle v0.1

## Purpose and scope

`nca/learning_cycle.py` implements a first bounded, testable learning loop over
a deliberately narrow numeric input/output grammar. It consumes structured
observations of the form `integer<TAB>label`, induces candidate modulo and
single-threshold rules, proposes discriminating probes, calls an explicitly
injected environment, and appends immutable candidate-revision events.

This is a controlled experiment harness, not a general natural-language
learner, autonomous agent, or trained neural model. It does not claim to learn
arbitrary articles or infer unrestricted concepts.

## Data flow

1. Validate raw observations and reject duplicate input values.
2. Run structural candidate discovery over the observations.
3. Induce candidates from the declared finite rule grammar.
4. Generate candidate probes within configured numeric bounds.
5. Rank probes by their ability to discriminate current hypotheses.
6. Execute at most `test_budget` probes through the caller-supplied
   `execute_environment` function.
7. Append a revision event for every candidate/probe pair.
8. Derive local candidate status from replayable revision history.

The environment provider is named in the report. Its output is an observation,
not ground truth. SUPPORTS and CHALLENGES mean only that a candidate's
prediction matched or did not match the recorded outcome in this scope.

## Evidence and independence

The current harness records observation IDs, source IDs, and the declared
execution provider. It does not yet model a general evidence provenance graph.
Repeated outputs from the same environment, copied observations, or multiple
agents using the same underlying data must not be treated as independent
corroboration. A future provenance-aware evidence layer must group records by
their source roots and preserve dependence explicitly; simply counting
agreement is prohibited.

## Persistence and recovery

The current `CandidateRevisionLedger` supports deterministic in-memory
replay and a JSON-compatible snapshot/restore contract. The bounded cycle
currently returns the ledger and report; it does not automatically persist
them to `KnowledgeArchive` or `AppendOnlyLearningLedger`. Those adapters are
available elsewhere in NCA but their end-to-end integration remains open.

## Validation

The focused tests cover structured input parsing, candidate induction,
discriminating probe execution, append-only revision creation, zero-budget
behavior, and invalid/duplicate inputs. CI now runs
`tests/test_learning_cycle.py` as a separate step.

## Explicit non-goals and next work

- No unrestricted article parsing or LLM policy adapter.
- No claim that a supported candidate is true or universally valid.
- No automatic winner selection or calibrated probability.
- No distributed worker execution or authoritative cloud persistence.
- No durable resume from a remote coordinator.
- No automatic provenance-independence inference.

Next: add portable serialization and archive/ledger integration for the
candidate revision snapshot; then introduce a provenance-aware evidence
contract before expanding beyond the finite numeric grammar.
