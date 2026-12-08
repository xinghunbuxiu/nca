# SEGMENTATION-08 initial CI failure 01

Date: 2026-12-05

The first exact-head workflow run failed 8 of 183 tests. The evaluator worker's strict input schema expected only target_id and response_pattern, but the coordinator forwarded the full target-worker observation, including context_id and status. This was an adapter contract mismatch, not a change to the scientific protocol.

The failure is preserved. The coordinator now projects each target observation to the evaluator's explicit allowlist before forwarding it. Target gold remains evaluator-only; the target worker payload remains unchanged and label-free.

Failed Push: https://github.com/xinghunbuxiu/nca/actions/runs/47537329188
Failed PR: https://github.com/xinghunbuxiu/nca/actions/runs/47537333014
