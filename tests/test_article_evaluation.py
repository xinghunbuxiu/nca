import json
from pathlib import Path
import unittest

from nca.article_evaluation import ArticleEvaluationError, FRAME_FIELDS, score_article_interpretation, score_reviewed_article_benchmark
from nca.article_benchmark_runner import run_article_interpretation_benchmark


FIXTURE = Path(__file__).parent / "fixtures" / "article_interpretation_benchmark.json"


class ArticleEvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.benchmark = json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.cases = cls.benchmark["cases"]

    def perfect_predictions(self):
        return {
            case["id"]: {
                "abstained": False,
                "frame": case["expected_frame"].copy(),
                "evidence_start": case["evidence_start"],
                "evidence_end": case["evidence_end"],
            }
            for case in self.cases
        }



    def test_reviewed_benchmark_gate_rejects_draft_annotation_status(self):
        with self.assertRaisesRegex(ArticleEvaluationError, "not independently adjudicated"):
            score_reviewed_article_benchmark(self.benchmark, self.perfect_predictions())

    def test_reviewed_benchmark_gate_requires_two_distinct_annotators_and_adjudicator(self):
        benchmark = dict(self.benchmark)
        benchmark["annotation_status"] = "ADJUDICATED"
        benchmark["annotation_review"] = {
            "protocol_version": "1.0",
            "independent_annotations": [
                {"annotator_id": "reviewer-a", "record_id": "ann-a", "sha256": "a" * 64},
                {"annotator_id": "reviewer-b", "record_id": "ann-b", "sha256": "b" * 64},
            ],
            "adjudicator_id": "adjudicator-c",
            "adjudication_record": {"record_id": "decision", "sha256": "c" * 64},
            "reviewed_case_ids": [case["id"] for case in self.cases],
        }
        result = score_reviewed_article_benchmark(benchmark, self.perfect_predictions())
        self.assertEqual(result["annotation_status"], "ADJUDICATED")
        self.assertEqual(result["annotation_reviewed_case_count"], 6)
        self.assertEqual(result["annotation_review_provenance"],
                         "manifest_references_only_not_independently_verified")
        benchmark["annotation_review"]["adjudicator_id"] = "reviewer-a"
        with self.assertRaisesRegex(ArticleEvaluationError, "distinct"):
            score_reviewed_article_benchmark(benchmark, self.perfect_predictions())

    def test_reviewed_benchmark_gate_requires_complete_case_coverage(self):
        benchmark = dict(self.benchmark)
        benchmark["annotation_status"] = "ADJUDICATED"
        benchmark["annotation_review"] = {
            "protocol_version": "1.0",
            "independent_annotations": [
                {"annotator_id": "reviewer-a", "record_id": "ann-a", "sha256": "a" * 64},
                {"annotator_id": "reviewer-b", "record_id": "ann-b", "sha256": "b" * 64},
            ],
            "adjudicator_id": "adjudicator-c",
            "adjudication_record": {"record_id": "decision", "sha256": "c" * 64},
            "reviewed_case_ids": [case["id"] for case in self.cases[:-1]],
        }
        with self.assertRaisesRegex(ArticleEvaluationError, "every benchmark case"):
            score_reviewed_article_benchmark(benchmark, self.perfect_predictions())

    def test_blind_runner_does_not_pass_gold_annotation_to_backend(self):
        class BlindBackend:
            backend_id = "test-blind-backend"
            backend_version = "1"
            def __init__(self): self.requests = []
            def infer(self, request):
                self.requests.append(request)
                return json.dumps({"schema_version": 1, "claim_frames": []})
        backend = BlindBackend()
        run = run_article_interpretation_benchmark(self.benchmark, backend)
        self.assertEqual(len(run.predictions), 6)
        self.assertEqual(run.errors, {})
        self.assertTrue(all(item["abstained"] for item in run.predictions.values()))
        self.assertTrue(all(not hasattr(req, "expected_frame") and not hasattr(req, "quote")
                            and not hasattr(req, "phenomenon") for req in backend.requests))
        self.assertTrue(all(req.article_id.startswith("blind-") for req in backend.requests))

    def test_blind_runner_preserves_all_validated_claims(self):
        class MultiClaimBackend:
            backend_id = "multi"
            backend_version = "1"
            def infer(self, request):
                sid = request.evidence_spans[0].span_id
                frame = {"claim_id":"c1","subject":"x","predicate":"y","object":"z",
                         "polarity":"UNKNOWN","modality":"UNKNOWN","conditions":[],
                         "population_scope":None,"temporal_scope":None,"quantitative_qualifiers":[],
                         "relation_kind":"UNKNOWN","evidence_span_ids":[sid]}
                return json.dumps({"schema_version":1,"claim_frames":[frame,dict(frame,claim_id="c2")]})
        run = run_article_interpretation_benchmark(
            {"benchmark_id":"one","version":"1","cases":[{"id":"X","article_text":"甲。"}]},
            MultiClaimBackend())
        self.assertEqual(run.errors, {})
        self.assertEqual(len(run.predictions["X"]["frames"]), 2)
        self.assertFalse(run.predictions["X"]["abstained"])
        self.assertEqual([item["frame"]["subject"] for item in run.predictions["X"]["frames"]], ["x", "x"])

    def test_relation_precision_recall_f1_are_scored_separately_from_claims(self):
        gold_a = self.cases[0]["expected_frame"].copy()
        gold_b = self.cases[1]["expected_frame"].copy()
        cases = [{
            "id": "REL", "article_text": "甲乙丙丁戊己",
            "expected_frames": [gold_a, gold_b],
            "expected_relations": [{"source_claim_index": 0, "target_claim_index": 1, "relation_kind": "SUPPORTS"}],
        }]
        predictions = {"REL": {
            "abstained": False,
            "frames": [
                {"claim_id": "p-a", "frame": gold_a, "evidence_spans": [{"start": 0, "end": 2}]},
                {"claim_id": "p-b", "frame": gold_b, "evidence_spans": [{"start": 2, "end": 4}]},
            ],
            "relations": [{
                "relation_id": "r-1", "source_claim_id": "p-a", "target_claim_id": "p-b",
                "relation_kind": "SUPPORTS", "evidence_spans": [{"start": 0, "end": 4}],
            }],
        }}
        result = score_article_interpretation(cases, predictions)
        self.assertEqual(result["claim_f1"], 1.0)
        self.assertEqual(result["relation_precision"], 1.0)
        self.assertEqual(result["relation_recall"], 1.0)
        self.assertEqual(result["relation_f1"], 1.0)

    def test_wrong_relation_does_not_reduce_claim_score_but_reduces_relation_score(self):
        gold_a = self.cases[0]["expected_frame"].copy()
        gold_b = self.cases[1]["expected_frame"].copy()
        cases = [{
            "id": "REL-WRONG", "article_text": "甲乙丙丁戊己",
            "expected_frames": [gold_a, gold_b],
            "expected_relations": [{"source_claim_index": 0, "target_claim_index": 1, "relation_kind": "SUPPORTS"}],
        }]
        predictions = {"REL-WRONG": {
            "abstained": False,
            "frames": [
                {"claim_id": "p-a", "frame": gold_a, "evidence_spans": [{"start": 0, "end": 2}]},
                {"claim_id": "p-b", "frame": gold_b, "evidence_spans": [{"start": 2, "end": 4}]},
            ],
            "relations": [{
                "relation_id": "r-1", "source_claim_id": "p-a", "target_claim_id": "p-b",
                "relation_kind": "CONTRADICTS", "evidence_spans": [{"start": 0, "end": 4}],
            }],
        }}
        result = score_article_interpretation(cases, predictions)
        self.assertEqual(result["claim_f1"], 1.0)
        self.assertEqual(result["relation_f1"], 0.0)
        self.assertEqual(result["unsupported_relation_count"], 1)
        self.assertEqual(result["missed_relation_count"], 1)

    def test_blind_runner_preserves_argument_graph_and_evidence_offsets(self):
        class ArgumentBackend:
            backend_id = "argument-backend"
            backend_version = "1"
            def infer(self, request):
                sid = request.evidence_spans[0].span_id
                frame = {"claim_id": "c1", "subject": "模型", "predicate": "学习", "object": "文章",
                         "polarity": "POSITIVE", "modality": "POSSIBLE", "conditions": [],
                         "population_scope": None, "temporal_scope": None, "quantitative_qualifiers": [],
                         "relation_kind": "UNKNOWN", "evidence_span_ids": [sid]}
                return json.dumps({"schema_version": 1, "claim_frames": [frame],
                    "argument_structure": {"nodes": [{"node_id": "n1", "claim_id": "c1",
                        "roles": ["THESIS"], "attribution": "AUTHOR_STATED", "evidence_span_ids": [sid]}],
                        "links": []}})
        run = run_article_interpretation_benchmark(
            {"benchmark_id": "argument-run", "version": "1", "cases": [{"id": "A", "article_text": "模型学习文章。"}]},
            ArgumentBackend())
        prediction = run.predictions["A"]
        self.assertEqual(run.to_dict()["schema_version"], 4)
        self.assertEqual(prediction["argument_structure"]["nodes"][0]["roles"], ["THESIS"])
        self.assertEqual(prediction["argument_structure"]["nodes"][0]["evidence_spans"], [{"start": 0, "end": 7}])

    def test_argument_roles_and_links_are_scored_independently(self):
        gold_a, gold_b = self.cases[0]["expected_frame"].copy(), self.cases[1]["expected_frame"].copy()
        case = {"id": "ARG", "article_text": "甲乙丙丁戊己", "expected_frames": [gold_a, gold_b],
                "expected_argument_structure": {"nodes": [{"claim_index": 0, "roles": ["THESIS"]},
                    {"claim_index": 1, "roles": ["PREMISE"]}],
                    "links": [{"source_claim_index": 1, "target_claim_index": 0, "link_kind": "SUPPORTS"}]}}
        pred = {"abstained": False, "frames": [
            {"claim_id": "p-a", "frame": gold_a, "evidence_spans": [{"start": 0, "end": 2}]},
            {"claim_id": "p-b", "frame": gold_b, "evidence_spans": [{"start": 2, "end": 4}]}],
            "argument_structure": {"nodes": [
                {"node_id": "n-a", "claim_id": "p-a", "roles": ["THESIS"], "evidence_spans": [{"start": 0, "end": 2}]},
                {"node_id": "n-b", "claim_id": "p-b", "roles": ["PREMISE"], "evidence_spans": [{"start": 2, "end": 4}]}],
                "links": [{"link_id": "l1", "source_claim_id": "p-b", "target_claim_id": "p-a",
                    "link_kind": "SUPPORTS", "evidence_spans": [{"start": 0, "end": 4}]}]}}
        result = score_article_interpretation([case], {"ARG": pred})
        self.assertEqual(result["claim_f1"], 1.0)
        self.assertEqual(result["argument_role_f1"], 1.0)
        self.assertEqual(result["argument_link_f1"], 1.0)

    def test_wrong_argument_roles_and_link_direction_do_not_change_claim_score(self):
        gold_a, gold_b = self.cases[0]["expected_frame"].copy(), self.cases[1]["expected_frame"].copy()
        case = {"id": "ARG-WRONG", "article_text": "甲乙丙丁戊己", "expected_frames": [gold_a, gold_b],
                "expected_argument_structure": {"nodes": [{"claim_index": 0, "roles": ["THESIS"]},
                    {"claim_index": 1, "roles": ["PREMISE"]}],
                    "links": [{"source_claim_index": 1, "target_claim_index": 0, "link_kind": "SUPPORTS"}]}}
        pred = {"abstained": False, "frames": [
            {"claim_id": "p-a", "frame": gold_a, "evidence_spans": [{"start": 0, "end": 2}]},
            {"claim_id": "p-b", "frame": gold_b, "evidence_spans": [{"start": 2, "end": 4}]}],
            "argument_structure": {"nodes": [
                {"node_id": "n-a", "claim_id": "p-a", "roles": ["PREMISE"], "evidence_spans": [{"start": 0, "end": 2}]},
                {"node_id": "n-b", "claim_id": "p-b", "roles": ["THESIS"], "evidence_spans": [{"start": 2, "end": 4}]}],
                "links": [{"link_id": "l1", "source_claim_id": "p-a", "target_claim_id": "p-b",
                    "link_kind": "ATTACKS", "evidence_spans": [{"start": 0, "end": 4}]}]}}
        result = score_article_interpretation([case], {"ARG-WRONG": pred})
        self.assertEqual(result["claim_f1"], 1.0)
        self.assertEqual(result["argument_role_f1"], 0.0)
        self.assertEqual(result["argument_link_f1"], 0.0)
        self.assertEqual(result["unsupported_argument_role_count"], 2)
        self.assertEqual(result["missed_argument_link_count"], 1)

    def test_argument_prediction_rejects_dangling_claim_and_out_of_range_evidence(self):
        gold = self.cases[0]["expected_frame"].copy()
        case = {"id": "ARG-BAD", "article_text": "甲乙丙", "expected_frames": [gold]}
        base = {"abstained": False, "frames": [
            {"claim_id": "p1", "frame": gold, "evidence_spans": [{"start": 0, "end": 1}]}]}
        dangling = dict(base, argument_structure={"nodes": [
            {"node_id": "n", "claim_id": "missing", "roles": ["THESIS"], "evidence_spans": [{"start": 0, "end": 1}]}], "links": []})
        with self.assertRaisesRegex(ArticleEvaluationError, "unknown or duplicate claim"):
            score_article_interpretation([case], {"ARG-BAD": dangling})
        outside = dict(base, argument_structure={"nodes": [
            {"node_id": "n", "claim_id": "p1", "roles": ["THESIS"], "evidence_spans": [{"start": 0, "end": 4}]}], "links": []})
        with self.assertRaisesRegex(ArticleEvaluationError, "outside source"):
            score_article_interpretation([case], {"ARG-BAD": outside})

    def test_perfect_predictions_score_one_with_full_coverage(self):
        result = score_article_interpretation(self.cases, self.perfect_predictions())
        self.assertEqual(result["benchmark_size"], 6)
        self.assertEqual(result["coverage"], 1.0)
        self.assertEqual(result["frame_field_accuracy"], 1.0)
        self.assertEqual(result["exact_frame_accuracy_on_attempted"], 1.0)
        self.assertEqual(result["exact_evidence_match_rate_on_attempted"], 1.0)

    def test_negation_error_is_visible_in_field_and_exact_frame_scores(self):
        predictions = self.perfect_predictions()
        predictions["ART-001"]["frame"]["polarity"] = "POSITIVE"
        result = score_article_interpretation(self.cases, predictions)
        self.assertLess(result["per_field_accuracy"]["polarity"], 1.0)
        self.assertLess(result["exact_frame_accuracy_on_attempted"], 1.0)

    def test_scope_error_is_not_hidden_by_other_correct_fields(self):
        predictions = self.perfect_predictions()
        predictions["ART-003"]["frame"]["population_scope"] = "所有人"
        result = score_article_interpretation(self.cases, predictions)
        self.assertLess(result["per_field_accuracy"]["population_scope"], 1.0)

    def test_wrong_evidence_offset_reduces_exact_evidence_score(self):
        predictions = self.perfect_predictions()
        predictions["ART-002"]["evidence_start"] += 1
        result = score_article_interpretation(self.cases, predictions)
        self.assertLess(result["exact_evidence_match_rate_on_attempted"], 1.0)

    def test_abstention_is_reported_separately_from_accuracy(self):
        predictions = self.perfect_predictions()
        predictions["ART-006"] = {
            "abstained": True, "frame": None,
            "evidence_start": None, "evidence_end": None,
        }
        result = score_article_interpretation(self.cases, predictions)
        self.assertAlmostEqual(result["coverage"], 5 / 6)
        self.assertAlmostEqual(result["abstention_rate"], 1 / 6)
        self.assertEqual(result["exact_frame_accuracy_on_attempted"], 1.0)


    def test_abstention_lowers_all_case_score_and_is_visible_by_phenomenon(self):
        predictions = self.perfect_predictions()
        predictions["ART-005"] = {
            "abstained": True, "frame": None,
            "evidence_start": None, "evidence_end": None,
        }
        result = score_article_interpretation(self.cases, predictions)
        self.assertEqual(result["exact_frame_accuracy_over_all_cases"], 5 / 6)
        self.assertEqual(result["exact_evidence_match_rate_over_all_cases"], 5 / 6)
        self.assertEqual(result["gold_evidence_coverage_rate_over_all_cases"], 5 / 6)
        causal = result["per_phenomenon"]["causality"]
        self.assertEqual(causal["coverage"], 0.0)
        self.assertEqual(causal["exact_frame_accuracy_over_all_cases"], 0.0)

    def test_per_phenomenon_breakdown_reports_population_scope(self):
        result = score_article_interpretation(self.cases, self.perfect_predictions())
        self.assertEqual(result["per_phenomenon"]["population_scope"]["total"], 1)
        self.assertEqual(result["per_phenomenon"]["population_scope"]["exact_frame_accuracy_on_attempted"], 1.0)

    def test_abstention_cannot_smuggle_a_prediction(self):
        predictions = self.perfect_predictions()
        predictions["ART-006"] = {
            "abstained": True, "frame": self.cases[-1]["expected_frame"],
            "evidence_start": None, "evidence_end": None,
        }
        with self.assertRaisesRegex(ArticleEvaluationError, "must not include"):
            score_article_interpretation(self.cases, predictions)


    def test_multi_claim_scoring_penalizes_unsupported_and_missing_claims(self):
        gold_a = self.cases[0]["expected_frame"].copy()
        gold_b = self.cases[1]["expected_frame"].copy()
        extra = self.cases[2]["expected_frame"].copy()
        cases = [{"id": "MULTI", "article_text": "甲乙丙丁戊己庚辛", "expected_frames": [gold_a, gold_b], "phenomenon": "multi_claim"}]
        predictions = {"MULTI": {"abstained": False, "frames": [
            {"frame": gold_a, "evidence_spans": [{"start": 0, "end": 2}]},
            {"frame": gold_b, "evidence_spans": [{"start": 2, "end": 4}]},
            {"frame": extra, "evidence_spans": [{"start": 4, "end": 6}]},
        ]}}
        result = score_article_interpretation(cases, predictions)
        self.assertEqual(result["gold_claim_count"], 2)
        self.assertEqual(result["predicted_claim_count"], 3)
        self.assertEqual(result["matched_claim_count"], 2)
        self.assertEqual(result["unsupported_claim_count"], 1)
        self.assertEqual(result["missed_claim_count"], 0)
        self.assertAlmostEqual(result["claim_precision"], 2 / 3)
        self.assertEqual(result["claim_recall"], 1.0)
        self.assertAlmostEqual(result["claim_f1"], 0.8)

    def test_duplicate_predictions_cannot_match_one_gold_claim_twice(self):
        gold = self.cases[0]["expected_frame"].copy()
        cases = [{"id": "DUP", "article_text": "甲乙丙", "expected_frames": [gold]}]
        predictions = {"DUP": {"abstained": False, "frames": [
            {"frame": gold, "evidence_spans": [{"start": 0, "end": 1}]},
            {"frame": gold, "evidence_spans": [{"start": 1, "end": 2}]},
        ]}}
        result = score_article_interpretation(cases, predictions)
        self.assertEqual(result["matched_claim_count"], 1)
        self.assertEqual(result["unsupported_claim_count"], 1)

    def test_gold_evidence_must_match_source(self):
        cases = [dict(case) for case in self.cases]
        cases[0]["quote"] = "not the source"
        with self.assertRaisesRegex(ArticleEvaluationError, "does not match source"):
            score_article_interpretation(cases, self.perfect_predictions())

    def test_prediction_case_set_must_be_exact(self):
        predictions = self.perfect_predictions()
        predictions.pop("ART-006")
        with self.assertRaisesRegex(ArticleEvaluationError, "exactly match"):
            score_article_interpretation(self.cases, predictions)


if __name__ == "__main__":
    unittest.main()
