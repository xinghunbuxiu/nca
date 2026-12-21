            with self.assertRaisesRegex(ReferencePanelError, "different payload"):
                ledger.append(event_id="event-001", event={"type": "REVIEW_RETRACTED"})

    def test_durable_ledger_detects_persisted_tampering(self):
        with tempfile.TemporaryDirectory() as directory:
            path = directory + "/panel-ledger.json"
            ledger = DurableReferencePanelLedger(path)
            ledger.append(event_id="event-001", event={"type": "AUDIT_NOTE"})
            with open(path, "r", encoding="utf-8") as stream:
                state = json.load(stream)
            state["events"][0]["event"]["type"] = "REWRITTEN"
            with open(path, "w", encoding="utf-8") as stream:
                json.dump(state, stream)
            with self.assertRaisesRegex(ReferencePanelError, "digest mismatch"):
                DurableReferencePanelLedger(path).snapshot()