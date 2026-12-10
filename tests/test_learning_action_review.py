import unittest
from nca.learning_action_review import ActionOutcomeAssessment, ObservedLearningAction, PlannedLearningAction, review_learning_action

class ActionReviewTests(unittest.TestCase):
    def setUp(self):
        self.plan=PlannedLearningAction("a",("source","evidence"),5)
        self.observed=ObservedLearningAction("a","SUCCEEDED",("source","evidence"),("e1",),4)
        self.assessment=ActionOutcomeAssessment("USEFUL","Relevant output","reviewer","1","policy","1")
    def test_useful_qualified_review_advances(self):
        result=review_learning_action(self.plan,self.observed,self.assessment,reviewer_qualified=True)
        self.assertEqual(result.next_step,"ASSESS_EVIDENCE")
        self.assertFalse(result.gap_solved)
    def test_missing_review_holds(self):
        result=review_learning_action(self.plan,self.observed,None,reviewer_qualified=False)
        self.assertEqual(result.next_step,"HOLD_FOR_REVIEW")
    def test_unqualified_review_holds(self):
        result=review_learning_action(self.plan,self.observed,self.assessment,reviewer_qualified=False)
        self.assertEqual(result.next_step,"HOLD_FOR_REVIEW")
    def test_not_useful_replans(self):
        assessment=ActionOutcomeAssessment("NOT_USEFUL","Irrelevant","reviewer","1","policy","1")
        self.assertEqual(review_learning_action(self.plan,self.observed,assessment,reviewer_qualified=True).next_step,"REPLAN")
    def test_executor_cannot_set_usefulness(self):
        with self.assertRaises(TypeError):
            ObservedLearningAction("a","SUCCEEDED",("source",),("e1",),1,usefulness="USEFUL")
    def test_action_ids_must_match(self):
        with self.assertRaisesRegex(ValueError,"IDs must match"):
            review_learning_action(self.plan,ObservedLearningAction("other","FAILED",(),(),0),None,reviewer_qualified=False)

if __name__ == "__main__": unittest.main()
