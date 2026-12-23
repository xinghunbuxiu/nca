import unittest
from experiments.segmentation11_multi_reviewer_adjudication import audit_multi_reviewer_adjudication

class MultiReviewerTests(unittest.TestCase):
    def setUp(self):
        self.links = [{"link_id":"L1","state":"PROPOSED","revision":0}]
        self.subs = [
            {"submission_id":"s1","link_id":"L1","expected_revision":0,"reviewer_id":"r1","submitted_at":"2026-12-22T10:00:00Z","proposed_state":"ACCEPTED","rationale":"review A","evidence_refs":["fixture:a"]},
            {"submission_id":"s2","link_id":"L1","expected_revision":0,"reviewer_id":"r2","submitted_at":"2026-12-22T10:01:00+01:00","proposed_state":"REJECTED","rationale":"review B","evidence_refs":["fixture:b"]},
        ]
    def resolution(self, result):
        c=result["conflicts"][0]
        return {"resolution_id":"res1","conflict_id":c["conflict_id"],"adjudicator_id":"senior-reviewer","resolved_at":"2026-12-22T12:00:00Z","expected_revision":0,"selected_state":"ACCEPTED","rationale":"explicit evidence-based resolution","evidence_refs":["fixture:resolution"],"submission_ids":c["submission_ids"]}
    def test_disagreement_is_preserved_and_unresolved(self):
        r=audit_multi_reviewer_adjudication(self.links,self.subs)
        self.assertEqual(r["totals"]["unresolved_conflict_count"],1)
        self.assertEqual(len(r["submissions"]),2)
        self.assertEqual(r["effective_links"]["L1"],{"state":"PROPOSED","revision":0})
        self.assertTrue(all(r["invariants"].values()))
    def test_input_order_does_not_change_result(self):
        a=audit_multi_reviewer_adjudication(self.links,self.subs)
        b=audit_multi_reviewer_adjudication(self.links,list(reversed(self.subs)))
        self.assertEqual(a,b)
    def test_explicit_resolution_advances_revision(self):
        base=audit_multi_reviewer_adjudication(self.links,self.subs)
        r=audit_multi_reviewer_adjudication(self.links,self.subs,[self.resolution(base)])
        self.assertEqual(r["effective_links"]["L1"],{"state":"ACCEPTED","revision":1})
        self.assertEqual(r["totals"]["resolved_conflict_count"],1)
        self.assertTrue(all(r["invariants"].values()))
    def test_incomplete_resolution_refs_rejected(self):
        base=audit_multi_reviewer_adjudication(self.links,self.subs)
        x=self.resolution(base); x["submission_ids"]=["s1"]
        with self.assertRaises(ValueError): audit_multi_reviewer_adjudication(self.links,self.subs,[x])
    def test_resolution_cannot_choose_unsubmitted_state(self):
        base=audit_multi_reviewer_adjudication(self.links,self.subs)
        x=self.resolution(base); x["selected_state"]="RETRACTED"
        with self.assertRaises(ValueError): audit_multi_reviewer_adjudication(self.links,self.subs,[x])
    def test_resolution_must_follow_submissions(self):
        base=audit_multi_reviewer_adjudication(self.links,self.subs)
        x=self.resolution(base); x["resolved_at"]="2026-12-22T09:00:00Z"
        with self.assertRaises(ValueError): audit_multi_reviewer_adjudication(self.links,self.subs,[x])
    def test_duplicate_reviewer_submission_rejected(self):
        x=dict(self.subs[1],submission_id="s3")
        x["reviewer_id"]="r1"
        with self.assertRaises(ValueError): audit_multi_reviewer_adjudication(self.links,self.subs+[x])
    def test_invalid_timestamp_rejected(self):
        x=dict(self.subs[0],submitted_at="2026-99-99T88:00:00Z")
        with self.assertRaises(ValueError): audit_multi_reviewer_adjudication(self.links,[x])
    def test_boolean_revisions_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "invalid revision"):
            audit_multi_reviewer_adjudication([{"link_id":"L1","state":"PROPOSED","revision":True}], [])
        bad_submission = dict(self.subs[0], expected_revision=False)
        with self.assertRaisesRegex(ValueError, "invalid expected_revision"):
            audit_multi_reviewer_adjudication(self.links, [bad_submission])
        base = audit_multi_reviewer_adjudication(self.links, self.subs)
        bad_resolution = self.resolution(base)
        bad_resolution["expected_revision"] = False
        with self.assertRaisesRegex(ValueError, "invalid resolution expected_revision"):
            audit_multi_reviewer_adjudication(self.links, self.subs, [bad_resolution])

    def test_same_position_is_not_false_conflict(self):
        x=dict(self.subs[1],proposed_state="ACCEPTED")
        r=audit_multi_reviewer_adjudication(self.links,[self.subs[0],x])
        self.assertEqual(r["totals"]["conflict_count"],0)
        self.assertEqual(r["effective_links"]["L1"],{"state":"PROPOSED","revision":0})

if __name__ == "__main__":
    unittest.main()
