import unittest
from nca.segmentation02_fixture import generate_segmentation02_fixture
from nca.segmentation02_baselines import (
    empty_predictions, frequency_predictions, fixed_length_predictions,
    longest_match_predictions,
)


class Segmentation02BaselineTests(unittest.TestCase):
    def setUp(self):
        self.fixture=generate_segmentation02_fixture(991)
        self.train=self.fixture.training
        self.validation=self.fixture.validation

    def test_empty_baseline_covers_every_validation_id(self):
        out=empty_predictions(self.validation)
        self.assertEqual(set(out),{r.observation_id for r in self.validation.observations})
        self.assertTrue(all(not spans for spans in out.values()))

    def test_frequency_baseline_uses_training_only(self):
        out=frequency_predictions(self.train,self.validation)
        self.assertEqual(set(out),{r.observation_id for r in self.validation.observations})
        self.assertTrue(all(isinstance(span,tuple) and len(span)==2
                            for spans in out.values() for span in spans))

    def test_fixed_length_baseline_validates_length(self):
        with self.assertRaisesRegex(ValueError,"length must be positive"):
            fixed_length_predictions(self.validation,0)

    def test_longest_match_outputs_nonoverlapping_increasing_spans(self):
        out=longest_match_predictions(self.train,self.validation)
        for spans in out.values():
            self.assertEqual(spans,sorted(spans))
            for left,right in zip(spans,spans[1:]):
                self.assertLessEqual(left[1],right[0])

    def test_baselines_never_emit_nonvalidation_ids(self):
        out=longest_match_predictions(self.train,self.validation)
        self.assertFalse(set(out)&{r.observation_id for r in self.fixture.final_heldout.observations})


if __name__=="__main__":
    unittest.main()
