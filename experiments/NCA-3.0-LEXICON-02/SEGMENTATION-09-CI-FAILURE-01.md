# SEGMENTATION-09 workflow wiring failure 01

Date: 2026-12-05

The first workflow-file update accidentally duplicated the workflow YAML body. GitHub Actions created a failed workflow run without a job for the malformed workflow revision.

This was a workflow-editing defect, not a learner or adjudication-policy failure. The complete workflow file was reconstructed from the retained full copy, verified to contain exactly one workflow declaration, and checked to include SEGMENTATION-09 paths, tests, and runner in both push and pull_request filters.

Failed workflow run: https://github.com/xinghunbuxiu/nca/actions/runs/47539192094
Corrected workflow validation runs:
- Push: https://github.com/xinghunbuxiu/nca/actions/runs/47539294987
- Pull request: https://github.com/xinghunbuxiu/nca/actions/runs/47539300946

Both corrected runs completed successfully with 192/192 tests. The failure is retained rather than deleted.
