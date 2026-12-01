"""Deterministic mechanism checks for NCA-1.5f provenance envelopes."""
import dataclasses
import json
from nca.provenance import SourceKey, create_envelope, verify_envelope, verify_chain

SECRET_A=b"source-A-secret-material-32-bytes!"
SECRET_B=b"source-B-secret-material-32-bytes!"

def evaluate():
    key=SourceKey("publisher-A","key-A1",SECRET_A)
    revoked=SourceKey("publisher-A","key-A1",SECRET_A,revoked_at="2026-06-01")
    compromised=SourceKey("publisher-A","key-A1",SECRET_A,compromised_from="2026-06-01")
    other=SourceKey("publisher-B","key-B1",SECRET_B)
    valid=create_envelope(key,1,"2026-02-01",{"subject":"Earth","relation":"IS_A","object":"planet"})
    tampered_payload=dataclasses.replace(valid,payload_json='{"subject":"Earth","relation":"IS_A","object":"star"}')
    tampered_mac=dataclasses.replace(valid,mac_sha256="0"*64)
    second=create_envelope(key,2,"2026-02-02",{"note":"second"},valid.envelope_hash())
    broken_chain=dataclasses.replace(second,previous_hash="f"*64)
    after_revoke=create_envelope(key,1,"2026-07-01",{"note":"late"})
    after_compromise=create_envelope(key,1,"2026-07-01",{"note":"compromised"})
    cases=[
      ("valid",verify_envelope(valid,key,"2026-12-01"),"VALID"),
      ("payload_tamper",verify_envelope(tampered_payload,key,"2026-12-01"),"INVALID_PAYLOAD"),
      ("mac_tamper",verify_envelope(tampered_mac,key,"2026-12-01"),"INVALID_MAC"),
      ("unknown_key",verify_envelope(valid,None,"2026-12-01"),"UNKNOWN_KEY"),
      ("wrong_publisher",verify_envelope(valid,other,"2026-12-01"),"KEY_IDENTITY_MISMATCH"),
      ("revoked_historical",verify_envelope(valid,revoked,"2026-12-01"),"VALID_PRE_REVOCATION"),
      ("post_revocation",verify_envelope(after_revoke,revoked,"2026-12-01"),"KEY_REVOKED"),
      ("post_compromise",verify_envelope(after_compromise,compromised,"2026-12-01"),"KEY_COMPROMISED"),
      ("chain_ok",verify_chain([valid,second],{"key-A1":key},"2026-12-01")[-1],"VALID"),
      ("chain_tamper",verify_chain([valid,broken_chain],{"key-A1":key},"2026-12-01")[-1],"INVALID_CHAIN"),
      ("future_evidence",verify_envelope(create_envelope(key,1,"2026-12-02",{"future":True}),key,"2026-12-01"),"FUTURE_EVIDENCE"),
      ("inactive_key",verify_envelope(create_envelope(key,1,"2026-02-01",{"old":True}),SourceKey("publisher-A","key-A1",SECRET_A,active_from="2026-03-01"),"2026-12-01"),"KEY_NOT_YET_ACTIVE")
    ]
    details=[{"case":name,"expected":expected,"actual":result.status,
              "passed":result.status==expected,"trusted_now":result.trusted_now,
              "evidence_hash_present":result.evidence_hash is not None}
             for name,result,expected in cases]
    return {"milestone":"NCA-1.5f","cases":len(details),
            "passed":sum(x["passed"] for x in details),
            "failed":sum(not x["passed"] for x in details),
            "all_passed":all(x["passed"] for x in details),
            "details":details,
            "limitations":[
              "HMAC-SHA256 is symmetric authentication, not a public-key digital signature or non-repudiation.",
              "Verifier must possess the shared secret; key distribution and secure storage are outside this prototype.",
              "Key revocation is evaluated using caller-supplied lifecycle dates; no certificate authority or trusted timestamp exists.",
              "Hash chaining detects edits/reordering only when a trusted chain head is retained; it does not prove claims true.",
              "No independent-source corroboration, fact-memory integration, or automatic natural-language evidence extraction."
            ]}
def main():
    result=evaluate()
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if not result["all_passed"]:
        raise SystemExit(1)
if __name__=="__main__": main()
