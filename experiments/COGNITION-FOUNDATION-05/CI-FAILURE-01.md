# FOUNDATION-05 CI-FAILURE-01 — runner import path

- Failed workflow run: `47297660147`
- Tested commit: `db4b5afa6e0e8e5afd1f639c8d35a16fbdeaee0f`
- Job: `bounded-induction`
- Unit tests: 7/7 passed.
- End-to-end runner: failed before experiment execution with `ModuleNotFoundError: No module named 'nca'`.
- Root cause: GitHub Actions executed `python experiments/run_cognition_foundation_05.py`; Python placed the `experiments/` directory, but not the repository root, on the import path.
- Correction: workflow now invokes the runner with `PYTHONPATH=.`.
- Classification: CI invocation/configuration failure. No experiment result was produced by this run.
- This failure record is permanent; the corrected run must be evaluated independently on its exact commit.
