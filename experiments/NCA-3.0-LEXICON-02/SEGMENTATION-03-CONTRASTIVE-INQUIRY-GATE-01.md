# SEGMENTATION-03 Contrastive Inquiry Protocol — Gate 01

Date: 2026-12-05
Status: PASS (protocol gate only)

## Exact CI

- Push workflow [47505695137](https://github.com/xinghunbuxiu/nca/actions/runs/47505695137), job `145629339847`: SUCCESS.
- PR workflow [47505698723](https://github.com/xinghunbuxiu/nca/actions/runs/47505698723), job `145629351696`: SUCCESS.
- Tested PR head: `6d957adb0e891fdad8ee25945b7d5c61dea1145b`.
- Focused SEGMENTATION-02/03 suite: **126 tests, all passed** on both runs.
- All 17 job steps completed, including the three-way validation gate, frozen baselines, proposer, revision, decision, interaction, inquiry policy, inquiry effect, multi-turn inquiry, and contrastive inquiry runner.

## Implementation

Added:
- `nca/segmentation03_contrastive_inquiry.py`
- `tests/test_segmentation03_contrastive_inquiry.py`
- `experiments/run_segmentation03_contrastive_inquiry.py`

The protocol:
- commits a contrastive inquiry before accepting an answer;
- requires at least two explicit alternatives;
- requires every alternative to tile the exact queried region without gaps or overlaps;
- binds every proposed span to a registered candidate occurrence and evidence IDs from that exact occurrence;
- requires every registered candidate occurrence in the region to be represented by at least one alternative, otherwise abstains by rejection;
- accepts a listed alternative, `NONE_OF_THE_ABOVE`, or `UNSURE`;
- writes occurrence-scoped feedback through the existing hash-chained revision journal;
- preserves contradictory answers as CONFLICT and does not promote feedback to another context;
- binds responses to inquiry digests and verifies checkpoint replay.

## Controlled runner output

- Registered alternatives: 2.
- Grounded candidate spans across alternatives: 3.
- Region decision before answer: UNKNOWN.
- After one synthetic selection of `one-unit`: SUPPORTED_LOCAL.
- Supported occurrences: 1; rejected occurrences: 2.
- Inquiry digest binding: true.
- Checkpoint replay identical: true.
- Teacher answer source: controlled synthetic fixture.
- Final-heldout accessed: false.

This is a protocol demonstration, not a comparison proving S2 is better than S1. The contrastive answer carries more information than a binary candidate-local answer, so raw interaction counts are not information-equivalent. No natural question quality, autonomous segmentation, semantic learning, or lexical grounding is established.

## Preserved failure

The first CI run [47505525296](https://github.com/xinghunbuxiu/nca/actions/runs/47505525296) ran 125 tests: 124 passed and one test expectation failed because an invented span was correctly rejected as unregistered before the test's later tiling assertion. The failure is preserved in `SEGMENTATION-03-CONTRASTIVE-INQUIRY-CI-FAILURE-01.md`. The test was split into separate unregistered-span and omitted-registered-candidate cases; the protocol validation order was not weakened.

## Next

Do not claim a learning improvement yet. The next experiment must construct a controlled validation fixture with complete and incomplete candidate inventories, compare S0/S1/S2 under an information-aware scoring rule, and ensure S2 abstains when it cannot enumerate grounded alternatives. Final-heldout remains sealed.
