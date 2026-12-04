import unittest

from nca.active_testing import TestProposal
from nca.cognition import Observation
from nca.controlled_environment import HiddenRuleEnvironment
from nca.hypotheses import Hypothesis
from nca.learning_episode import run_bounded_episode


def even_odd_rule(value):
    return "B" if value % 2 else "A"


def constant_a_rule(value):
    return "A"


class HiddenRuleEnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.hypotheses = (
            Hypothesis("h-parity", "q-output", "output depends on parity", "B for odd, A for even", "integer inputs"),
            Hypothesis("h-constant", "q-output", "output is always A", "A for all inputs", "integer inputs"),
        )
        self.proposals = (
            TestProposal("probe-3", "q-output", (("h-parity", "B"), ("h-constant", "A"))),
            TestProposal("probe-5", "q-output", (("h-parity", "B"), ("h-constant", "A"))),
        )
        self.initial = (
            Observation.create("initial-2", "input=2; observed_output=A", "initial"),
            Observation.create("initial-4", "input=4; observed_output=A", "initial"),
        )

    def test_hidden_parity_rule_supports_parity_prediction(self):
        env = HiddenRuleEnvironment(
            environment_id="env-parity",
            hidden_rule=even_odd_rule,
            test_inputs={"probe-3": 3, "probe-5": 5},
        )
        record, report = run_bounded_episode(
            hypotheses=self.hypotheses, proposals=self.proposals,
            initial_observations=self.initial, execute_test=env.execute, test_budget=1,
        )
        self.assertEqual(report.used_test_ids, ("probe-3",))
        self.assertEqual(dict(report.steps[0].evidence_relations), {
            "h-parity": "SUPPORTS", "h-constant": "CHALLENGES"
        })
        self.assertEqual(record.evidence[0].observation_id, "env-parity:probe-3")
        self.assertNotIn("hidden_rule", repr(record.snapshot()))
        self.assertEqual(env.executed_test_ids, ("probe-3",))

    def test_hidden_constant_rule_reverses_evidence(self):
        env = HiddenRuleEnvironment(
            environment_id="env-constant",
            hidden_rule=constant_a_rule,
            test_inputs={"probe-3": 3, "probe-5": 5},
        )
        _, report = run_bounded_episode(
            hypotheses=self.hypotheses, proposals=self.proposals,
            initial_observations=self.initial, execute_test=env.execute, test_budget=1,
        )
        self.assertEqual(dict(report.steps[0].evidence_relations), {
            "h-parity": "CHALLENGES", "h-constant": "SUPPORTS"
        })

    def test_environment_rejects_unknown_and_repeated_tests(self):
        env = HiddenRuleEnvironment(
            environment_id="env-guard",
            hidden_rule=even_odd_rule,
            test_inputs={"probe-3": 3},
        )
        with self.assertRaisesRegex(ValueError, "unknown"):
            env.execute("not-registered")
        env.execute("probe-3")
        with self.assertRaisesRegex(ValueError, "already"):
            env.execute("probe-3")

    def test_invalid_hidden_rule_output_is_rejected(self):
        env = HiddenRuleEnvironment(
            environment_id="env-invalid",
            hidden_rule=lambda _: "",
            test_inputs={"probe-3": 3},
        )
        with self.assertRaisesRegex(ValueError, "non-empty"):
            env.execute("probe-3")


if __name__ == "__main__":
    unittest.main()
