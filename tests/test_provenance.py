import dataclasses
import unittest
from nca.provenance import SourceKey, create_envelope, verify_envelope, verify_chain

SECRET=b"nca-test-key-material-32-bytes!!"

class ProvenanceTests(unittest.TestCase):
    def key(self,**kwargs):
        return SourceKey("source-A","key-1",SECRET,**kwargs)

    def test_valid_envelope_and_payload(self):
        e=create_envelope(self.key(),1,"2026-01-01",{"fact":"地球是行星","confidence":"asserted"})
        r=verify_envelope(e,self.key(),"2026-12-01")
        self.assertEqual((r.status,r.trusted_now),("VALID",True))
        self.assertEqual(e.payload()["fact"],"地球是行星")

    def test_tampered_payload_rejected(self):
        e=create_envelope(self.key(),1,"2026-01-01",{"fact":"原始事实"})
        changed=dataclasses.replace(e,payload_json='{"fact":"篡改事实"}')
        self.assertEqual(verify_envelope(changed,self.key(),"2026-12-01").status,"INVALID_PAYLOAD")

    def test_tampered_mac_rejected(self):
        e=create_envelope(self.key(),1,"2026-01-01",{"fact":"事实"})
        changed=dataclasses.replace(e,mac_sha256="0"*64)
        self.assertEqual(verify_envelope(changed,self.key(),"2026-12-01").status,"INVALID_MAC")

    def test_unknown_key_rejected(self):
        e=create_envelope(self.key(),1,"2026-01-01",{"fact":"事实"})
        self.assertEqual(verify_envelope(e,None,"2026-12-01").status,"UNKNOWN_KEY")

    def test_source_or_key_identity_mismatch(self):
        e=create_envelope(self.key(),1,"2026-01-01",{"fact":"事实"})
        other=SourceKey("other","key-1",SECRET)
        self.assertEqual(verify_envelope(e,other,"2026-12-01").status,"KEY_IDENTITY_MISMATCH")

    def test_key_revocation_preserves_historical_integrity_not_current_trust(self):
        original=self.key()
        e=create_envelope(original,1,"2026-02-01",{"fact":"事实"})
        revoked=self.key(revoked_at="2026-06-01")
        old_view=verify_envelope(e,revoked,"2026-05-01")
        new_view=verify_envelope(e,revoked,"2026-12-01")
        self.assertEqual(old_view.status,"VALID")
        self.assertTrue(old_view.trusted_now)
        self.assertEqual(new_view.status,"VALID_PRE_REVOCATION")
        self.assertFalse(new_view.trusted_now)

    def test_evidence_after_revocation_rejected(self):
        revoked=self.key(revoked_at="2026-06-01")
        with self.assertRaises(ValueError):
            create_envelope(revoked,1,"2026-07-01",{"fact":"late"})

    def test_compromise_invalidates_post_compromise_evidence(self):
        compromised=self.key(compromised_from="2026-06-01")
        e=create_envelope(self.key(),1,"2026-07-01",{"fact":"bad"})
        self.assertEqual(verify_envelope(e,compromised,"2026-12-01").status,"KEY_COMPROMISED")

    def test_sequence_and_previous_hash_are_enforced(self):
        key=self.key()
        first=create_envelope(key,1,"2026-01-01",{"n":1})
        second=create_envelope(key,2,"2026-01-02",{"n":2},first.envelope_hash())
        self.assertEqual([x.status for x in verify_chain([first,second],{"key-1":key},"2026-12-01")],["VALID","VALID"])
        broken=dataclasses.replace(second,previous_hash="f"*64)
        self.assertEqual(verify_chain([first,broken],{"key-1":key},"2026-12-01")[-1].status,"INVALID_CHAIN")

    def test_wrong_sequence_and_future_timestamp_rejected(self):
        e=create_envelope(self.key(),1,"2026-12-02",{"fact":"future"})
        self.assertEqual(verify_envelope(e,self.key(),"2026-12-01").status,"FUTURE_EVIDENCE")
        e2=create_envelope(self.key(),1,"2026-01-01",{"fact":"old"})
        self.assertEqual(verify_envelope(e2,self.key(),"2026-12-01",expected_sequence=2).status,"INVALID_CHAIN")

    def test_invalid_secret_and_date_rejected(self):
        with self.assertRaises(ValueError): SourceKey("s","k",b"short")
        with self.assertRaises(ValueError): SourceKey("s","k",SECRET,active_from="01-01-2026")

if __name__=="__main__": unittest.main()
