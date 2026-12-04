import unittest

from nca.active_testing import TestProposal
from nca.cognition import Observation
from nca.hypotheses import Hypothesis
from nca.learning_episode import TestResult, run_bounded_episode


class BoundedEpisodeTests(unittest.TestCase):
    def setUp(self):
        self.hypotheses = (
            Hypothesis("h-even", "q-rule", "even inputs map to A", "A", "fixture"),
            Hypothesis("h-odd", "q-rule", "odd inputs map to B", "B", "fixture"),
        )
        self.proposals = (
            TestProposal("test-1", "q-rule", (("h-even", "A"), ("h-odd", "B"))),
            TestProposal("test-2", "q-rule", (("h-even", "same"), ("h-odd", "same"))),
        )
        self.initial = (Observation.create("o-initial", "input 2 -> A", "initial-set"),)

    def test_selects_test_executes_and_appends_polarized_evidence(self):
        calls = []
        def execute(test_id):
            calls.append(test_id)
            return TestResult(test_id, Observation.create("o-result", "observed A", "environment"), "A")
        record, report = run_bounded_episode(
            hypotheses=self.hypotheses, proposals=self.proposals,
            initial_observations=self.initial, execute_test=execute, test_budget=2,
        )
        self.assertEqual(calls, ["test-1"])
        self.assertEqual(report.used_test_ids, ("test-1",))
        self.assertEqual(report.remaining_budget, 1)
        self.assertEqual(dict(report.steps[0].evidence_relations), {
            "h-even": "SUPPORTS", "h-odd": "CHALLENGES"
        })
        self.assertEqual(len(record.evidence), 2)
        self.assertEqual(report.observations[-1].content, "observed A")
        self.assertEqual(report.unresolved_hypothesis_ids, ("h-even", "h-odd"))

    def test_no_discriminating_test_preserves_uncertainty_without_execution(self):
        calls = []
        same = (TestProposal("same", "q-rule", (("h-even", "x"), ("h-odd", "x"))),)
        record, report = run_bounded_episode(
            hypotheses=self.hypotheses, proposals=same,
            initial_observations=self.initial,
            execute_test=lambda test_id: calls.append(test_id), test_budget=3,
        )
        self.assertEqual(calls, [])
        self.assertEqual(report.steps, ())
        self.assertEqual(report.remaining_budget, 3)
        self.assertEqual(report.unresolved_hypothesis_ids, ("h-even", "h-odd"))
        self.assertEqual(record.evidence, ())

    def test_budget_is_a_hard_upper_bound(self):
        proposals = (
            TestProposal("t1", "q-rule", (("h-even", "A"), ("h-odd", "B"))),
            TestProposal("t2", "q-rule", (("h-even", "C"), ("h-odd", "D"))),
        )
        calls = []
        def execute(test_id):
            calls.append(test_id)
            return TestResult(test_id, Observation.create("obs-" + test_id, "outcome", "env"), "A")
        _, report = run_bounded_episode(
            hypotheses=self.hypotheses, proposals=proposals,
            initial_observations=self.initial, execute_test=execute, test_budget=1,
        )
        self.assertEqual(len(calls), 1)
        self.assertEqual(report.remaining_budget, 0)

    def test_environment_result_must_match_selected_test(self):
        with self.assertRaisesRegex(ValueError, "different test"):
            run_bounded_episode(
                hypotheses=self.hypotheses, proposals=self.proposals,
                initial_observations=self.initial,
                execute_test=lambda _: TestResult(
                    "wrong", Observation.create("o", "x", "env"), "A"
                ),
                test_budget=1,
            )

    def test_negative_budget_rejected(self):
        with self.assertRaisesRegex(ValueError, "non-negative"):
            run_bounded_episode(
                hypotheses=self.hypotheses, proposals=self.proposals,
                initial_observations=self.initial, execute_test=lambda _: None,
                test_budget=-1,
            )


if __name__ == "__main__":
    unittest.main()
