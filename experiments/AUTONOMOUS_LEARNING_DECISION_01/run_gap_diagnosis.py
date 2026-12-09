"""Run the controlled, domain-neutral learning-gap diagnosis fixture."""
from nca.learning_gap_diagnosis import (
    CriterionAssessment, EvidenceLineage, SuccessCriterion, diagnose_learning_gaps,
)


def main() -> None:
    criteria = (
        SuccessCriterion("criterion-a", "Show the requested capability", 2),
        SuccessCriterion("criterion-b", "Explain an unresolved relationship"),
    )
    lineage = (
        EvidenceLineage("evidence-1", "source-root-a"),
        EvidenceLineage("evidence-2", "source-root-a"),
        EvidenceLineage("evidence-3", "source-root-b"),
    )
    assessments = (
        CriterionAssessment("assessment-1", "criterion-a", "SUPPORTS", ("evidence-1",)),
        CriterionAssessment("assessment-2", "criterion-a", "SUPPORTS", ("evidence-2",)),
        CriterionAssessment("assessment-3", "criterion-b", "CHALLENGES", ("evidence-3",)),
    )
    report = diagnose_learning_gaps(
        task_id="controlled-gap-fixture",
        criteria=criteria,
        assessments=assessments,
        evidence_lineage=lineage,
    )
    for item in report.criteria:
        print(f"{item.criterion_id}: {item.status} — {item.gap_reason}")
    print("Gaps:", ", ".join(report.gap_criterion_ids))


if __name__ == "__main__":
    main()
