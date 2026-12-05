# SEGMENTATION-07 Calibration / Target Process Isolation Gate 01

Date: 2026-12-05
Status: IMPLEMENTED — exact-head CI pending

## Research question

Can adjudicated calibration labels be consumed by a calibration subprocess while the target-response worker receives only unlabelled target observations and a label-free reliability summary?

## Architecture

- nca/segmentation07_calibration_worker.py accepts a strict schema containing calibration records, adjudicated answers, source groups, and the declared Beta prior. It returns only the source-reliability summary.
- nca/segmentation07_target_worker.py accepts only target IDs, context IDs, raw text, source responses, and the reduced reliability summary. Strict allowlists reject extra fields such as adjudicated labels, gold labels, family metadata, and canaries.
- nca/segmentation07_process.py orchestrates the two subprocesses. Calibration records are sent only to the calibration worker. The target worker receives no calibration record IDs or labels, only the derived source estimates and dependence metadata.
- Calibration IDs and target IDs must be disjoint; calibration context IDs and target context IDs must also be disjoint.
- Target disagreement remains CONFLICT; UNSURE remains UNKNOWN. The worker does not majority-vote or produce posterior target decisions.

## Synthetic validation

The deterministic runner uses two sources in one declared correlation group, three calibration records, and two unlabelled target observations. One target has contradictory UNIT / NOT_UNIT responses and remains CONFLICT; the other has UNSURE and remains UNKNOWN. The target worker receives only the calibration posterior summary.

## Security and scientific limits

This is a subprocess/API boundary, **not an OS sandbox**. It does not defend against a malicious same-user process, /proc inspection, debugger access, or host compromise. The orchestrator remains trusted and necessarily handles calibration records before sending them to the calibration process.

The target worker currently preserves response patterns and calibration status; it does not infer target truth, multiply source likelihoods, or learn source reliability from target data. The reliability estimates still depend on supplied adjudication and the calibration-to-target representativeness assumption. No final-heldout data was accessed.
