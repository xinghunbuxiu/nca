import unittest

from nca.cognition import Observation
from nca.references import ObservationReference, ObservationReferenceResolver


class ObservationReferenceResolverTests(unittest.TestCase):
    def setUp(self):
        self.observations = (
            Observation.create("turn-1", "植物需要水。", "dialogue:test"),
            Observation.create("turn-2", "今天讨论植物。", "dialogue:test"),
            Observation.create("turn-3", "猫属于动物。", "dialogue:test"),
        )
        self.resolver = ObservationReferenceResolver(
            self.observations,
            facts=(
                type("FactStub", (), {"source": "turn-1"})(),
                type("FactStub", (), {"source": "turn-3"})(),
            ),
            events=(
                {"sequence": 2, "type": "FACT_OBSERVED", "source": "turn-1"},
                {"sequence": 5, "type": "FACT_OBSERVED", "source": "turn-3"},
            ),
        )

    def test_ordinal_reference_returns_exact_observation_and_provenance(self):
        result = self.resolver.resolve(ObservationReference("ORDINAL", ordinal=2))
        self.assertEqual(result.status, "UNIQUE")
        candidate = result.candidates[0]
        self.assertEqual(candidate.sequence, 2)
        self.assertEqual(candidate.observation_id, "turn-2")
        self.assertEqual(candidate.content, "今天讨论植物。")
        self.assertEqual(candidate.fact_count, 0)

    def test_ordinal_reference_exposes_linked_fact_and_event_trace(self):
        result = self.resolver.resolve(ObservationReference("ORDINAL", ordinal=3))
        candidate = result.candidates[0]
        self.assertEqual(candidate.fact_count, 1)
        self.assertEqual(candidate.event_sequences, (5,))

    def test_missing_ordinal_abstains(self):
        result = self.resolver.resolve(ObservationReference("ORDINAL", ordinal=4))
        self.assertEqual(result.status, "NOT_FOUND")
        self.assertEqual(result.candidates, ())

    def test_anchor_reference_uses_exact_observation_id(self):
        result = self.resolver.resolve(ObservationReference(
            "ANCHORED", anchor_observation_id="turn-1"
        ))
        self.assertEqual(result.status, "UNIQUE")
        self.assertEqual(result.candidates[0].observation_id, "turn-1")

    def test_unknown_anchor_abstains(self):
        result = self.resolver.resolve(ObservationReference(
            "ANCHORED", anchor_observation_id="turn-99"
        ))
        self.assertEqual(result.status, "NOT_FOUND")

    def test_invalid_reference_is_rejected(self):
        with self.assertRaises(ValueError):
            self.resolver.resolve(ObservationReference("ORDINAL", ordinal=0))


if __name__ == "__main__":
    unittest.main()
