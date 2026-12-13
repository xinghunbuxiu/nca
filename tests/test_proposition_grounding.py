import unittest

from nca.evidence_assessment import EvidencePolarity
from nca.proposition_grounding import (
    MeasurementOperator, ObservableProposition, PerceptualMeasurement,
    evaluate_proposition,
)


class PropositionGroundingTests(unittest.TestCase):
    def proposition(self, operator=MeasurementOperator.GREATER_THAN, value=35.0, unit="degC"):
        return ObservableProposition("surface_temperature", operator, value, unit)

    def test_measurement_above_threshold_supports(self):
        row = [PerceptualMeasurement("surface_temperature", 38.0, "degC", 0.95).to_dict()]
        self.assertEqual(evaluate_proposition(self.proposition(), row), EvidencePolarity.SUPPORTS)

    def test_measurement_below_threshold_refutes(self):
        row = [PerceptualMeasurement("surface_temperature", 20.0, "degC", 0.95).to_dict()]
        self.assertEqual(evaluate_proposition(self.proposition(), row), EvidencePolarity.REFUTES)

    def test_operator_boundary_is_explicit(self):
        row = [PerceptualMeasurement("surface_temperature", 35.0, "degC", 0.95).to_dict()]
        self.assertEqual(evaluate_proposition(self.proposition(MeasurementOperator.GREATER_OR_EQUAL), row), EvidencePolarity.SUPPORTS)
        self.assertEqual(evaluate_proposition(self.proposition(MeasurementOperator.GREATER_THAN), row), EvidencePolarity.REFUTES)

    def test_attribute_or_unit_mismatch_is_unknown(self):
        row = [PerceptualMeasurement("air_temperature", 38.0, "degC", 0.95).to_dict()]
        self.assertIsNone(evaluate_proposition(self.proposition(), row))
        row = [PerceptualMeasurement("surface_temperature", 38.0, "F", 0.95).to_dict()]
        self.assertIsNone(evaluate_proposition(self.proposition(), row))

    def test_low_confidence_is_unknown(self):
        row = [PerceptualMeasurement("surface_temperature", 38.0, "degC", 0.4).to_dict()]
        self.assertIsNone(evaluate_proposition(self.proposition(), row))

    def test_duplicate_matching_measurements_are_ambiguous(self):
        row = [
            PerceptualMeasurement("surface_temperature", 38.0, "degC", 0.95).to_dict(),
            PerceptualMeasurement("surface_temperature", 20.0, "degC", 0.95).to_dict(),
        ]
        self.assertIsNone(evaluate_proposition(self.proposition(), row))


if __name__ == "__main__":
    unittest.main()
