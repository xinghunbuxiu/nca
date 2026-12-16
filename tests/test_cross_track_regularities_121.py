import unittest
from nca.concept_formation import PerceptualObservation
from nca.proposition_grounding import PerceptualMeasurement
from experiments.cross_track_regularities_121 import analyze_cross_track_regularity

def obs(identifier, sequence, features, measurements=()):
    return PerceptualObservation(identifier, sequence, tuple(features), (float(sequence), 0.0), tuple(measurements))

class CrossTrackRegularities121Tests(unittest.TestCase):
    def test_shared_features_are_counted_across_tracks_without_merging(self):
        report = analyze_cross_track_regularity({
            "track-a": (obs("a1", 1, ("round", "red")),),
            "track-b": (obs("b1", 1, ("round", "green")),),
            "track-c": (obs("c1", 1, ("square", "blue")),)})
        row = next(x for x in report.features if x.feature == "round")
        self.assertEqual((row.track_count, row.track_ids), (2, ("track-a", "track-b")))
        self.assertEqual(report.track_count, 3)

    def test_repeated_observations_do_not_inflate_track_count(self):
        report = analyze_cross_track_regularity({
            "track-a": (obs("a1", 1, ("round",)), obs("a2", 2, ("round",)), obs("a3", 3, ("round",))),
            "track-b": (obs("b1", 1, ("square",)),)})
        row = next(x for x in report.features if x.feature == "round")
        self.assertEqual((row.track_count, row.observation_count), (1, 3))
        self.assertEqual(row.observation_frequency, 0.75)

    def test_variable_features_are_preserved(self):
        report = analyze_cross_track_regularity({
            "track-a": (obs("a1", 1, ("round", "red")), obs("a2", 2, ("round", "shiny"))),
            "track-b": (obs("b1", 1, ("round", "green")),)})
        self.assertEqual({x.feature for x in report.features}, {"round", "red", "shiny", "green"})
        self.assertEqual(next(x for x in report.features if x.feature == "round").observation_count, 3)

    def test_measurements_keep_attribute_unit_and_modality_separate(self):
        report = analyze_cross_track_regularity({
            "track-a": (obs("a1", 1, ("round",), (
                PerceptualMeasurement("size", 7.0, "cm", 0.9, "vision"),
                PerceptualMeasurement("size", 3.0, "score", 0.8, "touch"))),),
            "track-b": (obs("b1", 1, ("round",), (
                PerceptualMeasurement("size", 8.0, "cm", 0.9, "vision"),)),)})
        self.assertEqual(len(report.measurements), 2)
        visual = next(x for x in report.measurements if x.modality == "vision")
        tactile = next(x for x in report.measurements if x.modality == "touch")
        self.assertEqual((visual.minimum, visual.maximum, visual.mean), (7.0, 8.0, 7.5))
        self.assertEqual(tactile.mean, 3.0)

    def test_cooccurrence_requires_same_observation(self):
        report = analyze_cross_track_regularity({
            "track-a": (obs("a1", 1, ("red",)), obs("a2", 2, ("round",))),
            "track-b": (obs("b1", 1, ("red", "round")),)})
        pair = next(x for x in report.cooccurrences if x.features == ("red", "round"))
        self.assertEqual((pair.track_count, pair.track_ids), (1, ("track-b",)))

    def test_results_are_deterministic_under_mapping_order(self):
        a = {"track-b": (obs("b1", 1, ("round", "green")),),
             "track-a": (obs("a1", 1, ("round", "red")),)}
        self.assertEqual(analyze_cross_track_regularity(a),
                         analyze_cross_track_regularity(dict(reversed(list(a.items())))))

    def test_duplicate_observation_ids_across_tracks_are_rejected(self):
        with self.assertRaises(ValueError):
            analyze_cross_track_regularity({
                "track-a": (obs("same", 1, ("round",)),),
                "track-b": (obs("same", 1, ("round",)),)})

    def test_empty_or_invalid_tracks_are_rejected(self):
        with self.assertRaises(ValueError):
            analyze_cross_track_regularity({})
        with self.assertRaises(ValueError):
            analyze_cross_track_regularity({"track-a": ()})
        with self.assertRaises(ValueError):
            analyze_cross_track_regularity({"": (obs("a", 1, ("x",)),)})

if __name__ == "__main__":
    unittest.main()
