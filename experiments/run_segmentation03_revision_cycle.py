"""Run an occurrence-scoped feedback/revision cycle on public synthetic text only."""
from __future__ import annotations

import json

from nca.segmentation03_candidate_proposer import propose_candidates
from nca.segmentation03_feedback import OccurrenceFeedback
from nca.segmentation03_hypotheses import CandidateHypothesisStore
from nca.segmentation03_revision import CandidateRevisionJournal


def main():
    observations = {
        "context-a": "我看山海风来到海边",
        "context-b": "听说山海风吹过山谷",
        "context-c": "远处山海风记录远方",
    }
    proposal = propose_candidates(observations)
    candidate = next(row for row in proposal["candidates"]
                     if row["surface"] == "山海风")
    store = CandidateHypothesisStore(observations)
    for row in proposal["candidates"]:
        for occurrence in row["occurrences"]:
            evidence_ids = next(
                item["evidence_id"] for item in proposal["evidence"]
                if item["observation_id"] == occurrence["observation_id"]
                and item["start"] == occurrence["start"]
                and item["end"] == occurrence["end"]
            )
            store.add_occurrence(
                row["candidate_id"], occurrence["observation_id"],
                occurrence["start"], occurrence["end"], [evidence_ids],
            )
    journal = CandidateRevisionJournal(store)
    selected = candidate["occurrences"]
    first, second = selected[0], selected[1]

    def event(event_id, sequence, occurrence, judgment):
        return OccurrenceFeedback(
            event_id, sequence, occurrence["observation_id"],
            occurrence["start"], occurrence["end"], judgment,
            "synthetic-reviewer", "controlled protocol exercise",
        )

    revisions = []
    revisions.append(journal.append_feedback(
        candidate["candidate_id"], event("feedback-1", 1, first, "UNIT_HERE")
    ))
    revisions.append(journal.append_feedback(
        candidate["candidate_id"], event("feedback-2", 2, second, "NOT_UNIT_HERE")
    ))
    status_after_context_split = journal.store().candidate_status(candidate["candidate_id"])
    revisions.append(journal.append_feedback(
        candidate["candidate_id"], event("feedback-3", 3, first, "NOT_UNIT_HERE")
    ))
    restored = CandidateRevisionJournal.restore(observations, journal.snapshot())

    report = {
        "experiment": "NCA-3.0-SEGMENTATION-03-REVISION-CYCLE-01",
        "classification": "synthetic_occurrence_feedback_revision_protocol",
        "learner_input": "raw_text_and_opaque_observation_ids_only",
        "candidate_surface": candidate["surface"],
        "candidate_occurrence_count": len(selected),
        "candidate_inventory_count": len(proposal["candidates"]),
        "revision_count": len(revisions),
        "revision_status_transitions": [
            {"before": row["before_status"], "after": row["after_status"]}
            for row in revisions
        ],
        "status_after_context_scoped_feedback": status_after_context_split,
        "status_after_same_occurrence_conflict":
            restored.store().candidate_status(candidate["candidate_id"]),
        "snapshot_replay_identical": restored.snapshot() == journal.snapshot(),
        "append_only_revision_digests": [
            row["revision_digest"] for row in restored.revisions()
        ],
        "gold_labels_accessed": False,
        "final_heldout_status": "NOT_USED",
        "limitations": [
            "Feedback is synthetic and explicitly supplied; the system does not infer its correctness.",
            "The journal records scoped evidence transitions; it does not learn a global lexical rule.",
            "This does not test occurrence segmentation accuracy or semantic understanding.",
        ],
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
