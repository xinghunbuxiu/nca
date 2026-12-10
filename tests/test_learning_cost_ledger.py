import unittest
from nca.learning_cost_ledger import CostEntry,CostedResult,LearningCostLedger
class LearningCostLedgerTests(unittest.TestCase):
 def test_accumulates_stages(self):
  x=LearningCostLedger("credits",10).record(CostEntry("1","search",4,"credits","web","1")).record(CostEntry("2","review",3,"credits","reviewer","2"))
  self.assertEqual((x.total,x.remaining),(7,3))
 def test_overrun(self):
  x=LearningCostLedger("credits",2).record(CostEntry("1","review",3,"credits","reviewer","1"))
  self.assertTrue(x.exceeded)
 def test_mixed_units_rejected(self):
  with self.assertRaisesRegex(ValueError,"unit"): LearningCostLedger("credits",2).record(CostEntry("1","search",1,"tokens","web","1"))
 def test_duplicate_operation_rejected(self):
  x=LearningCostLedger("credits",2).record(CostEntry("1","search",1,"credits","web","1"))
  with self.assertRaisesRegex(ValueError,"unique"): x.record(CostEntry("1","review",1,"credits","r","1"))
 def test_costed_result_preserves_provider(self):
  x,v=LearningCostLedger("credits",4).record_result(operation_id="1",stage="review",result=CostedResult("ok",2,"credits","r","v3"))
  self.assertEqual((v,x.entries[0].provider_version),("ok","v3"))
 def test_negative_cost_rejected(self):
  with self.assertRaisesRegex(ValueError,"non-negative"): CostEntry("1","s",-1,"c","p","v").validate()
if __name__=="__main__": unittest.main()
