import unittest

from nca.token_association_learning import (
    LabeledToken, TokenAssociationLearner, evaluate,
)


class TokenAssociationLearningTests(unittest.TestCase):
    def training(self):
        return (
            LabeledToken("t-a-1", "a", "single_final"),
            LabeledToken("t-a-2", "a", "single_final"),
            LabeledToken("t-o-1", "o", "single_final"),
            LabeledToken("t-o-2", "o", "single_final"),
            LabeledToken("t-e-1", "e", "single_final"),
            LabeledToken("t-e-2", "e", "single_final"),
            LabeledToken("t-b-1", "b", "not_single_final"),
            LabeledToken("t-b-2", "b", "not_single_final"),
            LabeledToken("t-m-1", "m", "not_single_final"),
            LabeledToken("t-m-2", "m", "not_single_final"),
            LabeledToken("t-d-1", "d", "not_single_final"),
            LabeledToken("t-d-2", "d", "not_single_final"),
        )

    def test_learns_associations_from_teacher_labelled_examples(self):
        learner = TokenAssociationLearner(min_support=2, min_purity=1.0)
        associations = learner.fit(self.training())
        self.assertEqual(len(associations), 6)
        self.assertEqual(learner.predict("a")["label"], "single_final")
        self.assertEqual(learner.predict("o")["label"], "single_final")
        self.assertEqual(learner.predict("e")["label"], "single_final")
        self.assertEqual(learner.predict("b")["label"], "not_single_final")

    def test_heldout_examples_are_not_used_during_fit(self):
        learner = TokenAssociationLearner(min_support=2, min_purity=1.0)
        train = self.training()
        heldout = (
            LabeledToken("h-a-new-record", "a", "single_final"),
            LabeledToken("h-o-new-record", "o", "single_final"),
            LabeledToken("h-e-new-record", "e", "single_final"),
            LabeledToken("h-b-new-record", "b", "not_single_final"),
            LabeledToken("h-m-new-record", "m", "not_single_final"),
            LabeledToken("h-d-new-record", "d", "not_single_final"),
            LabeledToken("h-unknown", "ü", "not_single_final"),
        )
        before = learner.associations if learner._fitted else ()
        self.assertEqual(before, ())
        learner.fit(train)
        report = evaluate(learner, heldout)
        self.assertEqual(report["total"], 7)
        self.assertEqual(report["covered"], 6)
        self.assertEqual(report["correct"], 6)
        self.assertAlmostEqual(report["coverage"], 6 / 7)
        self.assertAlmostEqual(report["accuracy"], 6 / 7)
        self.assertEqual(report["results"][-1]["status"], "UNKNOWN")
        self.assertEqual(len(learner.associations), 6)

    def test_unknown_token_is_not_forced_into_a_known_class(self):
        learner = TokenAssociationLearner()
        learner.fit(self.training())
        self.assertEqual(learner.predict("ü")["status"], "UNKNOWN")
        self.assertEqual(learner.predict("i")["status"], "UNKNOWN")
        self.assertEqual(learner.predict("u")["status"], "UNKNOWN")
        self.assertIsNone(learner.predict("ü")["label"])

    def test_out_of_scope_unknown_is_a_correct_abstention_not_a_misclassification(self):
        learner = TokenAssociationLearner()
        learner.fit(self.training())
        report = evaluate(
            learner,
            (LabeledToken("heldout-u", "ü", "out_of_scope_for_p01"),),
            abstention_labels={"out_of_scope_for_p01"},
        )
        self.assertEqual(report["correct"], 1)
        self.assertEqual(report["correct_predictions"], 0)
        self.assertEqual(report["correct_abstentions"], 1)
        self.assertEqual(report["incorrect_abstentions"], 0)
        self.assertEqual(report["accuracy"], 1.0)
        self.assertEqual(report["coverage"], 0.0)
        self.assertIsNone(report["selective_accuracy"])
        self.assertTrue(report["results"][0]["correct_abstention"])

    def test_unknown_in_scope_token_remains_an_incorrect_abstention(self):
        learner = TokenAssociationLearner()
        learner.fit(self.training())
        report = evaluate(
            learner,
            (LabeledToken("heldout-i", "i", "single_final"),),
            abstention_labels={"out_of_scope_for_p01"},
        )
        self.assertEqual(report["correct"], 0)
        self.assertEqual(report["unknown"], 1)
        self.assertEqual(report["incorrect_abstentions"], 1)
        self.assertFalse(report["results"][0]["correct"])

    def test_conflicting_teacher_evidence_causes_abstention(self):
        learner = TokenAssociationLearner(min_support=2, min_purity=1.0)
        learner.fit((
            LabeledToken("x1", "a", "single_final"),
            LabeledToken("x2", "a", "single_final"),
            LabeledToken("x3", "a", "not_single_final"),
        ))
        result = learner.predict("a")
        self.assertEqual(result["status"], "CONFLICT")
        self.assertIsNone(result["label"])
        self.assertEqual(result["support"], 2)
        self.assertAlmostEqual(result["purity"], 2 / 3)

    def test_duplicate_evidence_id_is_rejected(self):
        learner = TokenAssociationLearner()
        with self.assertRaisesRegex(ValueError, "evidence IDs must be unique"):
            learner.fit((
                LabeledToken("same", "a", "single_final"),
                LabeledToken("same", "o", "single_final"),
            ))

    def test_fit_rejects_empty_training_data(self):
        with self.assertRaisesRegex(ValueError, "must not be empty"):
            TokenAssociationLearner().fit(())


if __name__ == "__main__":
    unittest.main()
