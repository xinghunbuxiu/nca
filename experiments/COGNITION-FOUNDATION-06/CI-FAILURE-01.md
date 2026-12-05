# FOUNDATION-06 CI-FAILURE-01 — evaluator file committed to wrong branch

- Failed Push workflow: `47310453595`
- Tested HEAD: `946c0c01be8541da251d66d5fd65e0372f5aba8e`
- Job: `adversarial-induction`
- Focused test collection failed with `ModuleNotFoundError: No module named 'nca.induction_evaluation'`.
- Root cause: the initial create-file operation for `nca/induction_evaluation.py` omitted the target research branch, so the file was committed to the repository default branch, while the tests and workflow were committed to `research/nca-3-0-learning-to-solution-model`.
- Correction: copied the exact evaluator source from the default branch into the NCA-3.0 research branch in commit `6aa1caa620e115e651ef620356e0d523ea3cbed3`.
- Classification: branch-targeting / integration failure. No evaluator assertions or adversarial experiment results were produced by this run.
- This failure remains permanently recorded; verify the corrected exact-head CI independently.
