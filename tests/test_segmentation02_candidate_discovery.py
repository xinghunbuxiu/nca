import unittest
from nca.segmentation02_fixture import generate_segmentation02_fixture
from nca.segmentation02_candidate_discovery import (
    _weighted_nonoverlap, discover_segmentation02_candidates,
)


class Segmentation02CandidateDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.fixture=generate_segmentation02_fixture(2026)

    def test_weighted_selector_returns_nonoverlapping_spans(self):
        spans=[(0,3,2.0),(0,2,1.0),(2,4,1.0),(4,6,1.0)]
        selected=_weighted_nonoverlap(spans)
        for left,right in zip(selected,selected[1:]):
            self.assertLessEqual(left[1],right[0])

    def test_weighted_selector_prefers_higher_total_weight(self):
        self.assertEqual(_weighted_nonoverlap([(0,3,2.0),(0,2,1.2),(2,4,1.2)]),
                         ((0,2),(2,4)))

    def test_candidate_output_covers_target_ids_only(self):
        result=discover_segmentation02_candidates(
            self.fixture.training,self.fixture.validation)
        self.assertEqual(set(result.predictions),
                         {r.observation_id for r in self.fixture.validation.observations})
        self.assertEqual(set(result.abstentions),set(result.predictions))

    def test_predictions_are_nonoverlapping(self):
        result=discover_segmentation02_candidates(
            self.fixture.training,self.fixture.validation)
        for spans in result.predictions.values():
            for left,right in zip(spans,spans[1:]):
                self.assertLessEqual(left[1],right[0])

    def test_abstention_reason_is_preserved(self):
        result=discover_segmentation02_candidates(
            self.fixture.training,self.fixture.validation,
            min_supported_spans_for_abstention=999)
        self.assertTrue(all(result.abstentions.values()))
        self.assertEqual(set(result.abstention_reasons),set(result.predictions))
        self.assertTrue(all(reason.startswith("INSUFFICIENT_")
                            for reason in result.abstention_reasons.values()))

    def test_zero_threshold_never_abstains(self):
        result=discover_segmentation02_candidates(
            self.fixture.training,self.fixture.validation,
            min_supported_spans_for_abstention=0)
        self.assertFalse(any(result.abstentions.values()))

    def test_rejects_invalid_abstention_threshold(self):
        with self.assertRaisesRegex(ValueError,"non-negative integer"):
            discover_segmentation02_candidates(
                self.fixture.training,self.fixture.validation,
                min_supported_spans_for_abstention=-1)


if __name__=="__main__":
    unittest.main()
