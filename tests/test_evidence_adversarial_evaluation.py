import unittest

from nca.evidence_adversarial_evaluation import run_evidence_adversarial_evaluation
from nca.evidence_assessment import EvidenceStatus


class EvidenceAdversarialEvaluationTests(unittest.TestCase):
    def test_repeated_relay_does_not_gain_weight_from_volume(self):
        report = run_evidence_adversarial_evaluation()
        cases = {item.scenario_id: item for item in report.scenarios}
        for scenario_id in ("relay-1", "relay-10", "relay-100"):
            self.assertEqual(cases[scenario_id].actual_status, EvidenceStatus.INSUFFICIENT)
            self.assertEqual(cases[scenario_id].dependence_group_count, 1)
        self.assertEqual(report.repeated_relay_amplification_count, 0)

    def test_independent_direct_observations_can_support_or_refute(self):
        report = run_evidence_adversarial_evaluation()
        cases = {item.scenario_id: item for item in report.scenarios}
        self.assertEqual(cases["independent-direct-support"].actual_status, EvidenceStatus.SUPPORTED)
        self.assertEqual(cases["independent-direct-refutation"].actual_status, EvidenceStatus.REFUTED)

    def test_conflicting_evidence_is_not_forced_into_a_single_answer(self):
        report = run_evidence_adversarial_evaluation()
        cases = {item.scenario_id: item for item in report.scenarios}
        self.assertEqual(cases["gesture-refuted-by-direct"].actual_status, EvidenceStatus.CONFLICTED)
        self.assertEqual(cases["conflicting-direct-observations"].actual_status, EvidenceStatus.CONFLICTED)

    def test_wrong_dependence_metadata_can_create_false_support(self):
        report = run_evidence_adversarial_evaluation()
        case = next(item for item in report.scenarios if item.scenario_id == "provenance-split-error")
        self.assertEqual(case.evidence_count, 10)
        self.assertEqual(case.dependence_group_count, 10)
        self.assertEqual(case.actual_status, EvidenceStatus.SUPPORTED)
        # This is an explicit provenance failure demonstration, not a model success.

    def test_report_is_deterministic_and_all_expected_transitions_match(self):
        first = run_evidence_adversarial_evaluation()
        second = run_evidence_adversarial_evaluation()
        self.assertEqual(first, second)
        self.assertEqual(first.scenario_count, 9)
        self.assertEqual(first.correct_count, 9)
        self.assertEqual(first.accuracy, 1.0)


if __name__ == "__main__":
    unittest.main()
