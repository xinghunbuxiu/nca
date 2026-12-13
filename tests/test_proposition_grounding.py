import unittest

from nca.evidence_assessment import EvidencePolarity
from nca.proposition_grounding import (
    MeasurementOperator, ObservableProposition, PerceptualMeasurement,
    evaluate_proposition, evaluate_cross_modal_proposition, CrossModalStatus,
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

    def test_cross_modal_agreement_is_not_an_independent_source_count(self):
        rows = [
            PerceptualMeasurement("object_width", 0.38, "m", 0.95, "visual_geometry").to_dict(),
            PerceptualMeasurement("object_width", 0.37, "m", 0.92, "tactile_contour").to_dict(),
        ]
        result = evaluate_cross_modal_proposition(ObservableProposition("object_width", MeasurementOperator.GREATER_THAN, 0.35, "m"), rows)
        self.assertEqual(result.status, CrossModalStatus.CONVERGENT_SUPPORT)
        self.assertEqual(result.polarity, EvidencePolarity.SUPPORTS)
        self.assertEqual(result.valid_channel_count, 2)

    def test_cross_modal_conflict_is_not_averaged(self):
        rows = [
            PerceptualMeasurement("object_width", 0.38, "m", 0.95, "visual_geometry").to_dict(),
            PerceptualMeasurement("object_width", 0.20, "m", 0.95, "tactile_contour").to_dict(),
        ]
        result = evaluate_cross_modal_proposition(ObservableProposition("object_width", MeasurementOperator.GREATER_THAN, 0.35, "m"), rows)
        self.assertEqual(result.status, CrossModalStatus.CROSS_MODAL_CONFLICT)
        self.assertIsNone(result.polarity)

    def test_low_confidence_channel_does_not_create_false_convergence(self):
        rows = [
            PerceptualMeasurement("object_width", 0.38, "m", 0.95, "visual_geometry").to_dict(),
            PerceptualMeasurement("object_width", 0.20, "m", 0.2, "tactile_contour").to_dict(),
        ]
        result = evaluate_cross_modal_proposition(ObservableProposition("object_width", MeasurementOperator.GREATER_THAN, 0.35, "m"), rows)
        self.assertEqual(result.status, CrossModalStatus.SINGLE_CHANNEL)
        self.assertEqual(result.polarity, EvidencePolarity.SUPPORTS)

    def test_duplicate_measurements_within_one_modality_are_ambiguous(self):
        rows = [
            PerceptualMeasurement("object_width", 0.38, "m", 0.95, "visual_geometry").to_dict(),
            PerceptualMeasurement("object_width", 0.37, "m", 0.95, "visual_geometry").to_dict(),
            PerceptualMeasurement("object_width", 0.38, "m", 0.95, "tactile_contour").to_dict(),
        ]
        result = evaluate_cross_modal_proposition(ObservableProposition("object_width", MeasurementOperator.GREATER_THAN, 0.35, "m"), rows)
        self.assertEqual(result.status, CrossModalStatus.SINGLE_CHANNEL)
        self.assertEqual(dict(result.modality_judgments)["visual_geometry"], None)

if __name__ == "__main__":
    unittest.main()
