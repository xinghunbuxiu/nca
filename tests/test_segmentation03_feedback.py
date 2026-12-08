import unittest
from nca.segmentation03_feedback import OccurrenceFeedback,OccurrenceFeedbackLedger


class Segmentation03FeedbackLedgerTests(unittest.TestCase):
    def setUp(self):
        self.observations={
            "obs-valid":"前文山海风后文",
            "obs-cross":"前文山海风铃后文",
        }
        self.ledger=OccurrenceFeedbackLedger(self.observations)

    def _event(self,event_id,sequence,oid,start,end,judgment,source="reviewer-A"):
        return OccurrenceFeedback(event_id,sequence,oid,start,end,judgment,source,"scoped review")

    def test_same_surface_can_be_supported_in_one_occurrence_and_rejected_in_another(self):
        self.ledger.append(self._event("e1",1,"obs-valid",2,5,"UNIT_HERE"))
        self.ledger.append(self._event("e2",2,"obs-cross",2,5,"NOT_UNIT_HERE","reviewer-B"))
        self.assertEqual(self.ledger.occurrence_status("obs-valid",2,5)["status"],"SUPPORTED_HERE")
        self.assertEqual(self.ledger.occurrence_status("obs-cross",2,5)["status"],"REJECTED_HERE")
        self.assertEqual(self.ledger.surface_status("山海风")["status"],"CONTEXT_DEPENDENT")

    def test_conflicting_feedback_for_same_occurrence_is_preserved(self):
        self.ledger.append(self._event("e1",1,"obs-valid",2,5,"UNIT_HERE"))
        self.ledger.append(self._event("e2",2,"obs-valid",2,5,"NOT_UNIT_HERE","reviewer-B"))
        status=self.ledger.occurrence_status("obs-valid",2,5)
        self.assertEqual(status["status"],"CONFLICT")
        self.assertEqual(status["evidence_event_ids"],["e1","e2"])

    def test_unsure_feedback_does_not_become_positive_or_negative(self):
        self.ledger.append(self._event("e1",1,"obs-valid",2,5,"UNSURE"))
        self.assertEqual(self.ledger.occurrence_status("obs-valid",2,5)["status"],"UNKNOWN")

    def test_feedback_is_occurrence_scoped_not_global(self):
        self.ledger.append(self._event("e1",1,"obs-valid",2,5,"UNIT_HERE"))
        self.assertEqual(self.ledger.occurrence_status("obs-cross",2,5)["status"],"UNREVIEWED")

    def test_duplicate_event_id_rejected(self):
        event=self._event("e1",1,"obs-valid",2,5,"UNIT_HERE")
        self.ledger.append(event)
        with self.assertRaisesRegex(ValueError,"unique"):
            self.ledger.append(event)

    def test_sequence_must_be_contiguous(self):
        with self.assertRaisesRegex(ValueError,"next contiguous"):
            self.ledger.append(self._event("e1",2,"obs-valid",2,5,"UNIT_HERE"))

    def test_invalid_span_and_unknown_observation_rejected(self):
        with self.assertRaisesRegex(ValueError,"in-range"):
            self.ledger.append(self._event("e1",1,"obs-valid",2,99,"UNIT_HERE"))
        with self.assertRaisesRegex(ValueError,"unknown observation"):
            self.ledger.append(self._event("e2",1,"missing",0,1,"UNIT_HERE"))

    def test_snapshot_restore_preserves_full_event_history_and_status(self):
        self.ledger.append(self._event("e1",1,"obs-valid",2,5,"UNIT_HERE"))
        self.ledger.append(self._event("e2",2,"obs-cross",2,5,"NOT_UNIT_HERE"))
        restored=OccurrenceFeedbackLedger.restore(self.observations,self.ledger.snapshot())
        self.assertEqual(restored.snapshot(),self.ledger.snapshot())
        self.assertEqual(restored.surface_status("山海风")["status"],"CONTEXT_DEPENDENT")

    def test_restore_rejects_tampered_event_order(self):
        snapshot={"schema_version":1,"events":[
            {"event_id":"e1","sequence":2,"observation_id":"obs-valid","start":2,"end":5,
             "judgment":"UNIT_HERE","source_id":"reviewer-A","reason":""}
        ]}
        with self.assertRaisesRegex(ValueError,"next contiguous"):
            OccurrenceFeedbackLedger.restore(self.observations,snapshot)

    def test_no_feedback_remains_unreviewed(self):
        self.assertEqual(self.ledger.surface_status("山海风")["status"],"UNREVIEWED")


if __name__=="__main__":unittest.main()
