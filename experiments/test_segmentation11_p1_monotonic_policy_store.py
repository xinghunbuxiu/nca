import shutil
import tempfile
import threading
import unittest
from pathlib import Path

from segmentation11_p1_monotonic_policy_store import (
    MonotonicPolicyStore, StaleCheckpointError, _checkpoint,
)


class MonotonicPolicyStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.database = self.root / "policy-state.sqlite3"
        self.store = MonotonicPolicyStore(self.database)
        self.root_fp = "a" * 64
        self.policy1 = self._verified(1, "1" * 64)
        self.initial = self.store._initialize_verified_policy(self.policy1)

    def tearDown(self):
        self.tmp.cleanup()

    def _verified(self, sequence, digest, generation=1, root_fp=None):
        return {
            "ok": True,
            "policy": {"generation": generation, "sequence": sequence},
            "generation": generation,
            "sequence": sequence,
            "policy_sha256": digest,
            "trust_root_public_key_sha256": root_fp or self.root_fp,
        }

    def _advance(self, sequence=2, digest="2" * 64):
        return self.store._advance_verified_policy(
            self._verified(sequence, digest),
            expected_sequence=sequence - 1,
            expected_policy_sha256=self.policy1["policy_sha256"] if sequence == 2 else "2" * 64,
            expected_checkpoint_sha256=self.initial["checkpoint_sha256"],
        )

    def test_initialize_and_read_require_external_checkpoint_pin(self):
        state = self.store.read(expected_checkpoint_sha256=self.initial["checkpoint_sha256"])
        self.assertEqual(state["sequence"], 1)
        with self.assertRaisesRegex(ValueError, "independently pinned checkpoint"):
            self.store.read(expected_checkpoint_sha256=None)

    def test_advance_is_exactly_one_sequence_and_returns_new_anchor(self):
        advanced = self._advance()
        self.assertEqual(advanced["sequence"], 2)
        self.assertTrue(advanced["external_anchor_update_required"])
        state = self.store.read(expected_checkpoint_sha256=advanced["checkpoint_sha256"])
        self.assertEqual(state["policy_sha256"], "2" * 64)

    def test_stale_external_checkpoint_detects_database_rollback(self):
        backup = self.root / "before-advance.sqlite3"
        shutil.copy2(self.database, backup)
        advanced = self._advance()
        shutil.copy2(backup, self.database)
        with self.assertRaisesRegex(StaleCheckpointError, "possible rollback"):
            self.store.read(expected_checkpoint_sha256=advanced["checkpoint_sha256"])

    def test_old_external_anchor_cannot_read_newer_head(self):
        advanced = self._advance()
        with self.assertRaisesRegex(StaleCheckpointError, "possible rollback"):
            self.store.read(expected_checkpoint_sha256=self.initial["checkpoint_sha256"])
        self.assertNotEqual(advanced["checkpoint_sha256"], self.initial["checkpoint_sha256"])

    def test_stale_compare_and_swap_is_rejected(self):
        advanced = self._advance()
        with self.assertRaisesRegex(StaleCheckpointError, "expected state is stale"):
            self.store._advance_verified_policy(
                self._verified(3, "3" * 64),
                expected_sequence=1,
                expected_policy_sha256=self.policy1["policy_sha256"],
                expected_checkpoint_sha256=advanced["checkpoint_sha256"])

    def test_sequence_gap_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "exactly one"):
            self.store._advance_verified_policy(
                self._verified(3, "3" * 64), expected_sequence=1,
                expected_policy_sha256=self.policy1["policy_sha256"],
                expected_checkpoint_sha256=self.initial["checkpoint_sha256"])

    def test_root_or_generation_change_requires_rotation_protocol(self):
        with self.assertRaisesRegex(ValueError, "generation change"):
            self.store._advance_verified_policy(
                self._verified(2, "2" * 64, generation=2),
                expected_sequence=1, expected_policy_sha256=self.policy1["policy_sha256"],
                expected_checkpoint_sha256=self.initial["checkpoint_sha256"])
        with self.assertRaisesRegex(ValueError, "fingerprint change"):
            self.store._advance_verified_policy(
                self._verified(2, "2" * 64, root_fp="b" * 64),
                expected_sequence=1, expected_policy_sha256=self.policy1["policy_sha256"],
                expected_checkpoint_sha256=self.initial["checkpoint_sha256"])

    def test_unverified_policy_rejected(self):
        with self.assertRaisesRegex(ValueError, "cryptographically verified"):
            self.store._advance_verified_policy(
                {"ok": False}, expected_sequence=1,
                expected_policy_sha256=self.policy1["policy_sha256"],
                expected_checkpoint_sha256=self.initial["checkpoint_sha256"])

    def test_ledger_tampering_is_detected(self):
        import sqlite3
        connection = sqlite3.connect(self.database)
        connection.execute("UPDATE checkpoint_events SET policy_sha256=? WHERE sequence=1", ("f" * 64,))
        connection.commit()
        connection.close()
        with self.assertRaisesRegex(ValueError, "hash-chain integrity"):
            self.store.read(expected_checkpoint_sha256=self.initial["checkpoint_sha256"])

    def test_two_concurrent_advances_have_one_winner(self):
        barrier = threading.Barrier(2)
        outcomes = []
        lock = threading.Lock()

        def contender(digest):
            barrier.wait()
            try:
                result = self.store._advance_verified_policy(
                    self._verified(2, digest),
                    expected_sequence=1,
                    expected_policy_sha256=self.policy1["policy_sha256"],
                    expected_checkpoint_sha256=self.initial["checkpoint_sha256"])
                outcome = ("ok", result)
            except (StaleCheckpointError, ValueError) as exc:
                outcome = ("rejected", str(exc))
            with lock:
                outcomes.append(outcome)

        threads = [threading.Thread(target=contender, args=("2" * 64,)),
                   threading.Thread(target=contender, args=("3" * 64,))]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=20)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertEqual(sum(kind == "ok" for kind, _ in outcomes), 1)
        self.assertEqual(sum(kind == "rejected" for kind, _ in outcomes), 1)
        winner = next(value for kind, value in outcomes if kind == "ok")
        current = self.store.read(expected_checkpoint_sha256=winner["checkpoint_sha256"])
        self.assertEqual(current["sequence"], 2)


    def test_head_lease_blocks_advance_until_decision_finishes(self):
        import time
        lease_entered = threading.Event()
        advance_started = threading.Event()
        advance_done = threading.Event()
        outcomes = []

        def contender():
            advance_started.set()
            try:
                outcomes.append(self._advance())
            except Exception as exc:
                outcomes.append(exc)
            finally:
                advance_done.set()

        with self.store.head_lease(
                expected_checkpoint_sha256=self.initial["checkpoint_sha256"]) as head:
            self.assertEqual(head["sequence"], 1)
            with self.assertRaises(TypeError):
                head["sequence"] = 99
            lease_entered.set()
            worker = threading.Thread(target=contender)
            worker.start()
            self.assertTrue(advance_started.wait(2))
            # BEGIN IMMEDIATE in the lease owns the SQLite writer reservation.
            self.assertFalse(advance_done.wait(0.35))
            self.assertEqual(self.store._verify_ledger(self.store._connect())["sequence"], 1)
        worker.join(timeout=20)
        self.assertFalse(worker.is_alive())
        self.assertTrue(advance_done.is_set())
        self.assertEqual(len(outcomes), 1)
        self.assertIsInstance(outcomes[0], dict)
        self.assertEqual(outcomes[0]["sequence"], 2)

    def test_head_lease_exception_rolls_back_and_releases_writer_lock(self):
        with self.assertRaisesRegex(RuntimeError, "abort decision"):
            with self.store.head_lease(
                    expected_checkpoint_sha256=self.initial["checkpoint_sha256"]) as head:
                self.assertEqual(head["checkpoint_sha256"], self.initial["checkpoint_sha256"])
                raise RuntimeError("abort decision")
        state = self.store.read(
            expected_checkpoint_sha256=self.initial["checkpoint_sha256"])
        self.assertEqual(state["sequence"], 1)
        advanced = self._advance()
        self.assertEqual(advanced["sequence"], 2)

    def test_head_lease_rejects_stale_external_anchor(self):
        advanced = self._advance()
        with self.assertRaisesRegex(StaleCheckpointError, "possible rollback"):
            with self.store.head_lease(
                    expected_checkpoint_sha256=self.initial["checkpoint_sha256"]):
                self.fail("stale lease must not yield")
        self.assertEqual(advanced["sequence"], 2)


if __name__ == "__main__":
    unittest.main()
