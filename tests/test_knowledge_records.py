import hashlib, unittest
from nca.knowledge_records import KnowledgeRecordError, calculate_content_digest, canonical_record_bytes, loads_record, seal_record, validate_record

def source_record():
 row={"schema":"NCA-KNOWLEDGE-RECORD","schema_version":"1.0.0","record_id":"src:article-001","record_type":"source","created_at":"2026-12-07T10:00:00+08:00","origin_node":"worker:alpha","producer":{"name":"nca-ingest","version":"0.1.0"},"provenance":{"method":"user_upload","method_version":"1"},"access":{"classification":"PRIVATE"},"retention":{"class":"STANDARD"},"lifecycle":{"state":"INGESTED"},"content_digest":"sha256:"+"0"*64,"payload":{"media_type":"text/plain","byte_length":12,"object_digest":"sha256:"+hashlib.sha256(b"hello world!").hexdigest(),"acquisition_method":"user_upload","title":"Example","language":"en"}}
 return seal_record(row)

class KnowledgeRecordTests(unittest.TestCase):
 def test_valid_source_record_seals_and_verifies(self): self.assertEqual(validate_record(source_record())["record_type"],"source")
 def test_canonical_digest_golden_vector(self):
  self.assertEqual(source_record()["content_digest"],"sha256:8daa9158235cefdefbfe47b7a7f04633674a2bb50c977e52b047d0a83c548dd3")
 def test_duplicate_uncertainty_items_rejected(self):
  r=source_record(); r["record_type"]="uncertainty"; r["payload"]={"target_ref":{"record_id":"claim:one","record_type":"claim"},"uncertainty_kind":"AMBIGUITY","reason":"ambiguous","missing_information":["x","x"]}; r["content_digest"]=calculate_content_digest(r)
  with self.assertRaisesRegex(KnowledgeRecordError,"duplicate values"): validate_record(r)
 def test_digest_detects_tampering(self):
  r=source_record(); r["payload"]["title"]="Tampered"
  with self.assertRaisesRegex(KnowledgeRecordError,"content_digest"): validate_record(r)
 def test_unknown_top_level_field_rejected(self):
  r=source_record(); r["surprise"]=True; r["content_digest"]=calculate_content_digest(r)
  with self.assertRaisesRegex(KnowledgeRecordError,"unknown fields"): validate_record(r)
 def test_unknown_payload_field_rejected(self):
  r=source_record(); r["payload"]["surprise"]=True; r["content_digest"]=calculate_content_digest(r)
  with self.assertRaisesRegex(KnowledgeRecordError,"unknown fields"): validate_record(r)
 def test_missing_required_field_rejected(self):
  r=source_record(); del r["payload"]["object_digest"]; r["content_digest"]=calculate_content_digest(r)
  with self.assertRaisesRegex(KnowledgeRecordError,"missing fields"): validate_record(r)
 def test_unknown_schema_version_rejected(self):
  r=source_record(); r["schema_version"]="2.0.0"; r["content_digest"]=calculate_content_digest(r)
  with self.assertRaisesRegex(KnowledgeRecordError,"unsupported schema version"): validate_record(r)
 def test_invalid_digest_syntax_rejected(self):
  r=source_record(); r["payload"]["object_digest"]="sha256:BAD"; r["content_digest"]=calculate_content_digest(r)
  with self.assertRaisesRegex(KnowledgeRecordError,"object_digest"): validate_record(r)
 def test_bool_is_not_byte_length(self):
  r=source_record(); r["payload"]["byte_length"]=True; r["content_digest"]=calculate_content_digest(r)
  with self.assertRaisesRegex(KnowledgeRecordError,"byte_length"): validate_record(r)
 def test_duplicate_json_keys_rejected(self):
  with self.assertRaisesRegex(KnowledgeRecordError,"duplicate object key"): loads_record('{"a":1,"a":2}')
 def test_non_finite_json_number_rejected(self):
  with self.assertRaises(KnowledgeRecordError): loads_record('{"x":NaN}')
 def test_canonical_bytes_are_stable_and_utf8(self):
  r=source_record(); self.assertEqual(canonical_record_bytes(r),canonical_record_bytes(dict(r))); self.assertIn(b"Example",canonical_record_bytes(r))
 def test_digest_excludes_itself(self):
  r=source_record(); self.assertEqual("sha256:"+__import__("hashlib").sha256(canonical_record_bytes(r,omit_content_digest=True)).hexdigest(),r["content_digest"])
 def test_reference_identifier_validation(self):
  r=source_record(); r["provenance"]["source_refs"]=[{"record_id":"bad id","record_type":"source"}]; r["content_digest"]=calculate_content_digest(r)
  with self.assertRaisesRegex(KnowledgeRecordError,"record identifier"): validate_record(r)
 def test_round_trip(self): 
  r=source_record(); self.assertEqual(loads_record(canonical_record_bytes(r)),r)
 def test_date_only_timestamp_rejected(self):
  r=source_record(); r["created_at"]="2026-12-07"; r["content_digest"]=calculate_content_digest(r)
  with self.assertRaisesRegex(KnowledgeRecordError,"include a date and time"): validate_record(r)
 def test_duplicate_aliases_rejected(self):
  r=source_record(); r["record_type"]="concept"; r["payload"]={"preferred_label":"知识","language":"zh","aliases":["知识","知识"]}; r["content_digest"]=calculate_content_digest(r)
  with self.assertRaisesRegex(KnowledgeRecordError,"duplicate values"): validate_record(r)
 def test_unknown_evidence_locator_field_rejected(self):
  r=source_record(); r["record_type"]="evidence"; r["payload"]={"evidence_kind":"TEST","source_ref":{"record_id":"src:article-001","record_type":"source"},"locator":{"byte_start":1,"unexpected":"x"}}; r["content_digest"]=calculate_content_digest(r)
  with self.assertRaisesRegex(KnowledgeRecordError,"unknown fields"): validate_record(r)


 def test_all_nine_record_types_validate(self):
  d="sha256:"+"a"*64
  ref={"record_id":"ref:one","record_type":"source","digest":d}
  payloads={
   "source":{"media_type":"text/plain","byte_length":0,"object_digest":d,"acquisition_method":"test"},
   "concept":{"preferred_label":"cognition","language":"en","aliases":["thinking"]},
   "claim":{"proposition":"A is B","claim_kind":"HYPOTHESIS","scope":"test scope"},
   "relation":{"subject":ref,"predicate":"related_to","object":{"record_id":"concept:one","record_type":"concept"}},
   "evidence":{"evidence_kind":"TEST","source_ref":ref,"locator":{"byte_start":0,"byte_end":1}},
   "uncertainty":{"target_ref":{"record_id":"claim:one","record_type":"claim"},"uncertainty_kind":"INSUFFICIENT_EVIDENCE","reason":"No independent evidence yet"},
   "learning_event":{"event_type":"EXTRACT","input_digests":[d],"output_refs":[{"record_id":"concept:one","record_type":"concept"}],"method":"test-extractor"},
   "correction":{"target_ref":{"record_id":"claim:one","record_type":"claim"},"action":"DISPUTE","reason":"Counter-evidence found"},
   "snapshot":{"anchor_revision":0,"event_head":d,"included_records":[ref],"filter_policy":"include accepted records"}
  }
  for kind,payload in payloads.items():
   with self.subTest(record_type=kind):
    row={"schema":"NCA-KNOWLEDGE-RECORD","schema_version":"1.0.0","record_id":kind+":record-1","record_type":kind,"created_at":"2026-12-07T10:00:00Z","origin_node":"worker:test","producer":{"name":"unit-test","version":"1"},"provenance":{"method":"test"},"access":{"classification":"INTERNAL"},"retention":{"class":"STANDARD"},"lifecycle":{"state":"UNDER_REVIEW"},"content_digest":"sha256:"+"0"*64,"payload":payload}
    self.assertEqual(validate_record(seal_record(row))["record_type"],kind)

if __name__=="__main__": unittest.main()
