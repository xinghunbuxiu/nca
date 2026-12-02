# NCA Experiment Archive Standard

## Purpose

Every experiment is a permanent research record, regardless of outcome. Failed, negative, inconclusive, superseded, and invalidated experiments are retained alongside successful experiments. Later work may correct an interpretation, but must never silently rewrite or erase the historical record.

This standard applies to all NCA research stages, including experiments that do not become production code.

## Required record for every experiment

Each experiment must preserve:

1. **Identity and intent** — stable experiment ID/version, date, research question, hypothesis, expected observations, and explicit success/failure criteria.
2. **Exact implementation** — repository, branch, commit SHA, relevant configuration, dependencies, and code changes. Do not rely on a moving branch name alone.
3. **Inputs and method** — dataset/fixture identity and hash where practical, parameters, random seeds, environment, commands, and evaluation procedure.
4. **Raw outcome** — complete test output, metrics, evaluator JSON, logs, artifacts, and artifact hashes. Preserve negative and failed outputs, not just summaries.
5. **Failure analysis** — classify what happened: implementation defect, experiment-design defect, test-oracle/fixture defect, environment/infrastructure failure, unsupported hypothesis, or unresolved cause. Keep the original failure evidence.
6. **Final disposition** — PASS, FAIL, PARTIAL, INCONCLUSIVE, or INVALID TEST, with a bounded statement of what the evidence does and does not establish.
7. **Reproduction and lineage** — exact reproduction steps and links to earlier/later experiments. A follow-up experiment references its predecessor; it does not replace it.
8. **Learning/story evidence** — only observed behavior may be used in child-facing growth-book material. Show failed attempts and revisions honestly; never anthropomorphize or exaggerate capability.

## Immutable-history rules

- Never delete a failed experiment because a later run passes.
- Never overwrite a historical result file with a newer result. Give each run or revision a distinct path/ID.
- Corrections to a report are appended as dated amendments explaining what changed and why; preserve the original wording and evidence.
- If a test was invalid, retain its output and mark the test INVALID TEST rather than relabeling it as a system failure or discarding it.
- Distinguish code failure, test expectation failure, malformed test fixture, CI infrastructure failure, and scientific/hypothesis failure.
- A passing CI run proves only the checks actually executed at the exact tested commit. It does not retroactively make earlier failed runs pass.
- Preserve both Push and PR CI run IDs and compare their evaluator artifacts when both are produced. Record byte length and SHA-256 for the embedded result.
- Keep experiment source, protocol, evaluator, raw artifacts, and human-readable conclusion linked from the current state index.

## Suggested repository layout

```text
experiments/
  <experiment-id>/
    README.md                 # protocol, hypothesis, scope, final disposition
    inputs/                   # immutable fixtures or references + hashes
    results/
      <run-id>-push.json
      <run-id>-pr.json
      <run-id>-logs.txt
    amendments/
      YYYY-MM-DD-<topic>.md
```

For existing experiments that use another layout, do not move or rewrite historical files merely to conform. Add links/index entries and apply this standard to new work.

## Finalization checklist

An experiment is not finalized until its exact commit, method, result, failures, limitations, CI evidence, artifact hashes, and follow-up decision are recorded. If evidence is incomplete, mark the record INCONCLUSIVE/PENDING rather than filling gaps with assumptions.

## NCA research principle

**Experiments may fail; records must not disappear. Conclusions may change; history must remain inspectable.**
