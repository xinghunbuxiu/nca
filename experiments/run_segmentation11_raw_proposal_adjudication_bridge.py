"""Run the controlled raw-proposal -> PROPOSED support-link bridge fixture."""
import json
from pathlib import Path
from experiments.run_segmentation11_raw_candidate_proposal import TRAINING, TARGETS, TRAINING_CONTEXTS
from experiments.segmentation11_raw_candidate_proposal import propose_raw_candidates
from experiments.segmentation11_raw_proposal_adjudication_bridge import materialize_proposals

proposal = propose_raw_candidates(
    TRAINING, TARGETS, method="FREQUENCY_OVERLAP",
    min_length=1, max_length=3, min_occurrences=3,
    min_distinct_observations=2, training_contexts=TRAINING_CONTEXTS,
    code_revision="SEG11-RAW-PROPOSAL-BRIDGE-FIXTURE-01",
)
result = materialize_proposals(
    proposal_result=proposal, training=TRAINING, targets=TARGETS,
    training_contexts=TRAINING_CONTEXTS,
    source_node_ids={key: "source-" + key for key in TARGETS},
    event_ids={key: "event-" + key for key in TARGETS},
)
if not all(result["invariants"].values()):
    raise SystemExit("raw proposal adjudication bridge invariant failed")
out = Path("experiments/results")
out.mkdir(parents=True, exist_ok=True)
(out / "seg11_raw_proposal_adjudication_bridge_01.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
lines = [
    "# SEG-11 Raw Proposal Adjudication Bridge 01", "",
    "Status: CONTROLLED FIXTURE PASS; NOT A NATURAL-LANGUAGE RESULT.", "",
    "- Target occurrences: " + str(len(result["occurrences"])),
    "- Proposed support links: " + str(len(result["support_links"])),
    "- Training provenance records: " + str(len(result["proposal_training_evidence"])),
    "- Active accepted support: " + str(len(result["active_accepted_support"])),
    "- Abstentions: " + str(len(result["abstentions"])), "",
    "All proposal links remain PROPOSED. Training matches are provenance-only and are not accepted support.",
    "Human adjudication lifecycle events are required before any link can become active.",
]
(out / "seg11_raw_proposal_adjudication_bridge_01.md").write_text(
    "\n".join(lines) + "\n", encoding="utf-8")
print(json.dumps({"invariants": result["invariants"],
                  "occurrences": len(result["occurrences"]),
                  "links": len(result["support_links"]),
                  "abstentions": len(result["abstentions"])}, ensure_ascii=False))
