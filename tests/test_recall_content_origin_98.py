import unittest

from experiments.recall_content_origin_98 import (
    AttributionStatus,
    ContentOriginKind,
    RecallContentRecord,
    _validate_record,
    run_experiment,
)


class RecallContentOrigin98Tests(unittest.TestCase):
    def test_recalled_inferred_and_expected_content_are_separate_kinds(self):
        result = run_experiment()
        kinds = {row["origin_kind"] for row in result["records"]}
        self.assertEqual(kinds, {"RECOLLECTED", "INFERRED", "EXPECTED"})

    def test_misleading_context_changes_attribution_not_actual_recall_origin(self):
        result = run_experiment()
        checks = result["checks"]
        self.assertEqual(checks["red_detail_actual_source"], ["current-episode-office"])
        self.assertEqual(checks["red_detail_context_attribution"], ["current-episode-kitchen"])
        self.assertTrue(checks["red_detail_flagged_misattributed"])

    def test_correct_and_ambiguous_source_attributions_remain_distinct(self):
        checks = run_experiment()["checks"]
        self.assertTrue(checks["blue_detail_source_matched"])
        self.assertTrue(checks["shared_object_source_ambiguous"])

    def test_inference_inherits_only_the_intersection_of_premise_sources(self):
        checks = run_experiment()["checks"]
        self.assertEqual(checks["inference_source_lineage"], ["current-episode-kitchen"])
        self.assertEqual(checks["inference_event_evidence_origins"], ["nca-prototype-98:current-episode-kitchen"])
        self.assertEqual(
            checks["inference_parent_signals"],
            ["object:cup", "detail:blue", "place:kitchen"],
        )

    def test_expectation_uses_historical_basis_and_is_not_current_recall(self):
        checks = run_experiment()["checks"]
        self.assertEqual(
            checks["expectation_basis_origins"],
            ["nca-prototype-98:prior-cup-kitchen-1",
             "nca-prototype-98:prior-cup-kitchen-2"],
        )
        self.assertTrue(checks["expectation_is_not_current_recall"])

    def test_same_value_can_exist_as_both_expectation_and_recalled_item_without_merging(self):
        self.assertTrue(
            run_experiment()["checks"][
                "same_content_has_separate_recalled_and_expected_records"
            ]
        )

    def test_recalled_record_requires_actual_source_and_supporting_signal(self):
        invalid = RecallContentRecord(
            "x", "detail:blue", ContentOriginKind.RECOLLECTED, (),
            supporting_signal_ids=("detail:blue",),
            attribution_status=AttributionStatus.UNRESOLVED,
        )
        with self.assertRaises(ValueError):
            _validate_record(invalid)

    def test_inferred_record_requires_multiple_premises_and_lineage(self):
        invalid = RecallContentRecord(
            "x", "claim", ContentOriginKind.INFERRED,
            source_event_ids=("episode-a",),
            inference_parent_signal_ids=("detail:blue",),
            attribution_status=AttributionStatus.INHERITED_FROM_PREMISES,
        )
        with self.assertRaises(ValueError):
            _validate_record(invalid)

    def test_expected_record_cannot_be_smuggled_into_current_recall(self):
        invalid = RecallContentRecord(
            "x", "place:kitchen", ContentOriginKind.EXPECTED,
            source_event_ids=("historical-1",),
            supporting_signal_ids=("place:kitchen",),
            expectation_event_id="expectation-1",
            attribution_status=AttributionStatus.NOT_APPLICABLE,
        )
        with self.assertRaises(ValueError):
            _validate_record(invalid)


if __name__ == "__main__":
    unittest.main()
