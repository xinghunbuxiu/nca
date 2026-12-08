#!/usr/bin/env python3
"""Transactional monotonic checkpoint store for SEG-11 P1 trust policies.

SQLite is a reference adapter for atomic compare-and-append semantics. It is
NOT an independent trust anchor: callers must obtain the expected checkpoint
digest from an authenticated channel outside this database and republish every
new checkpoint through that channel.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from types import MappingProxyType

SCHEMA = "NCA-SEG11-P1-MONOTONIC-CHECKPOINT-01"
_ZERO = "0" * 64
_HEX = re.compile(r"^[0-9a-f]{64}$")


class StaleCheckpointError(ValueError):
    """The caller's independently pinned checkpoint is not the current head."""


def _canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _require_digest(value: str, label: str) -> None:
    if not isinstance(value, str) or not _HEX.fullmatch(value):
        raise ValueError(label + " must be a lowercase SHA-256 digest")


def _verified_policy_fields(verified_policy: dict) -> tuple[int, int, str, str]:
    if not isinstance(verified_policy, dict) or verified_policy.get("ok") is not True:
        raise ValueError("a cryptographically verified trust policy is required")
    policy = verified_policy.get("policy")
    if not isinstance(policy, dict):
        raise ValueError("verified trust policy payload is missing")
    generation, sequence = verified_policy.get("generation"), verified_policy.get("sequence")
    if type(generation) is not int or generation < 1 or type(sequence) is not int or sequence < 1:
        raise ValueError("verified policy generation and sequence must be positive integers")
    policy_digest = verified_policy.get("policy_sha256")
    root_fingerprint = verified_policy.get("trust_root_public_key_sha256")
    _require_digest(policy_digest, "verified policy digest")
    _require_digest(root_fingerprint, "verified trust-root fingerprint")
    if policy.get("generation") != generation or policy.get("sequence") != sequence:
        raise ValueError("verified policy metadata does not match its payload")
    return generation, sequence, policy_digest, root_fingerprint


def _checkpoint(generation: int, sequence: int, policy_digest: str,
                root_fingerprint: str, previous: str) -> str:
    core = {
        "schema": SCHEMA,
        "generation": generation,
        "sequence": sequence,
        "policy_sha256": policy_digest,
        "trust_root_public_key_sha256": root_fingerprint,
        "previous_checkpoint_sha256": previous,
    }
    return _sha(_canonical(core))


class MonotonicPolicyStore:
    """SQLite compare-and-append reference implementation.

    expected_checkpoint_sha256 MUST come from independent authenticated
    storage, not from this database or a value cached beside it.
    """

    def __init__(self, database: Path):
        self.database = Path(database)
        if self.database.exists() and self.database.is_symlink():
            raise ValueError("checkpoint database must not be a symlink")
        self.database.parent.mkdir(parents=True, exist_ok=True)

    def _connect(self) -> sqlite3.Connection:
        if self.database.is_symlink():
            raise ValueError("checkpoint database must not be a symlink")
        connection = sqlite3.connect(str(self.database), timeout=15,
                                     isolation_level=None)
        connection.execute("PRAGMA busy_timeout=15000")
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    @staticmethod
    def _create_schema(connection: sqlite3.Connection) -> None:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS checkpoint_events ("
            "sequence INTEGER PRIMARY KEY, generation INTEGER NOT NULL, "
            "policy_sha256 TEXT NOT NULL, trust_root_public_key_sha256 TEXT NOT NULL, "
            "previous_checkpoint_sha256 TEXT NOT NULL, checkpoint_sha256 TEXT NOT NULL)"
        )
        connection.execute(
            "CREATE TABLE IF NOT EXISTS checkpoint_head ("
            "singleton INTEGER PRIMARY KEY CHECK(singleton=1), "
            "generation INTEGER NOT NULL, sequence INTEGER NOT NULL, "
            "policy_sha256 TEXT NOT NULL, trust_root_public_key_sha256 TEXT NOT NULL, "
            "checkpoint_sha256 TEXT NOT NULL)"
        )

    @staticmethod
    def _verify_ledger(connection: sqlite3.Connection) -> dict:
        rows = connection.execute(
            "SELECT sequence,generation,policy_sha256,trust_root_public_key_sha256,"
            "previous_checkpoint_sha256,checkpoint_sha256 "
            "FROM checkpoint_events ORDER BY sequence"
        ).fetchall()
        if not rows:
            raise ValueError("monotonic checkpoint ledger is empty")
        previous = _ZERO
        generation = None
        root_fingerprint = None
        for expected_sequence, row in enumerate(rows, 1):
            sequence, row_generation, policy_digest, row_root, prev, claimed = row
            if sequence != expected_sequence or prev != previous:
                raise ValueError("monotonic checkpoint sequence or predecessor is invalid")
            _require_digest(policy_digest, "ledger policy digest")
            _require_digest(row_root, "ledger trust-root fingerprint")
            actual = _checkpoint(row_generation, sequence, policy_digest, row_root, previous)
            if claimed != actual:
                raise ValueError("monotonic checkpoint hash-chain integrity failure")
            if generation is None:
                generation, root_fingerprint = row_generation, row_root
            elif row_generation != generation or row_root != root_fingerprint:
                raise ValueError("root/generation changed without an explicit rotation protocol")
            previous = claimed

        head = connection.execute(
            "SELECT generation,sequence,policy_sha256,trust_root_public_key_sha256,"
            "checkpoint_sha256 FROM checkpoint_head WHERE singleton=1"
        ).fetchone()
        expected_head = (generation, len(rows), rows[-1][2], root_fingerprint, previous)
        if head != expected_head:
            raise ValueError("monotonic checkpoint head does not match append-only ledger")
        return {
            "generation": generation,
            "sequence": len(rows),
            "policy_sha256": rows[-1][2],
            "trust_root_public_key_sha256": root_fingerprint,
            "checkpoint_sha256": previous,
        }

    @staticmethod
    def _verify_policy_files(policy_path: Path, signature_path: Path,
                             root_public_key: Path, *,
                             expected_root_public_key_sha256: str,
                             expected_policy_sha256: str,
                             expected_generation: int,
                             expected_sequence: int) -> dict:
        # The formal store boundary performs cryptographic verification itself.
        from segmentation11_p1_witness_trust_policy import verify_trust_policy
        return verify_trust_policy(
            Path(policy_path), Path(signature_path), Path(root_public_key),
            expected_root_public_key_sha256=expected_root_public_key_sha256,
            expected_policy_sha256=expected_policy_sha256,
            expected_generation=expected_generation,
            expected_sequence=expected_sequence,
        )

    def initialize(self, policy_path: Path, signature_path: Path,
                   root_public_key: Path, *,
                   expected_root_public_key_sha256: str,
                   expected_policy_sha256: str,
                   expected_generation: int,
                   expected_sequence: int) -> dict:
        """Initialize only from policy artifacts verified inside this module."""
        verified = self._verify_policy_files(
            policy_path, signature_path, root_public_key,
            expected_root_public_key_sha256=expected_root_public_key_sha256,
            expected_policy_sha256=expected_policy_sha256,
            expected_generation=expected_generation,
            expected_sequence=expected_sequence,
        )
        return self._initialize_verified_policy(verified)

    def _initialize_verified_policy(self, verified_policy: dict) -> dict:
        generation, sequence, policy_digest, root_fingerprint = _verified_policy_fields(verified_policy)
        if sequence != 1:
            raise ValueError("initial monotonic policy sequence must be 1")
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            self._create_schema(connection)
            if connection.execute("SELECT 1 FROM checkpoint_head WHERE singleton=1").fetchone():
                raise ValueError("monotonic policy store is already initialized")
            checkpoint = _checkpoint(generation, sequence, policy_digest, root_fingerprint, _ZERO)
            connection.execute(
                "INSERT INTO checkpoint_events VALUES (?,?,?,?,?,?)",
                (sequence, generation, policy_digest, root_fingerprint, _ZERO, checkpoint),
            )
            connection.execute(
                "INSERT INTO checkpoint_head VALUES (1,?,?,?,?,?)",
                (generation, sequence, policy_digest, root_fingerprint, checkpoint),
            )
            connection.commit()
            return {"ok": True, "generation": generation, "sequence": sequence,
                    "policy_sha256": policy_digest,
                    "trust_root_public_key_sha256": root_fingerprint,
                    "checkpoint_sha256": checkpoint}
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @contextmanager
    def head_lease(self, *, expected_checkpoint_sha256: str):
        """Hold a SQLite writer reservation across a policy-head decision.

        Cooperating writers using this database cannot advance the head until
        the context exits. This is a local SQLite lease, not a distributed lock
        or an independent trust anchor. The caller must retain the lease through
        the complete authorization/release critical section.
        """
        _require_digest(expected_checkpoint_sha256, "independently pinned checkpoint")
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            state = self._verify_ledger(connection)
            if state["checkpoint_sha256"] != expected_checkpoint_sha256:
                raise StaleCheckpointError(
                    "stored checkpoint differs from independently pinned checkpoint; possible rollback"
                )
            # A detached immutable snapshot prevents callers from mutating the
            # state used for the lease's authorization comparison.
            snapshot = MappingProxyType(dict(state))
            yield snapshot
            # Re-check before commit so unexpected local ledger mutation is
            # detected even though cooperating writers are already excluded.
            current = self._verify_ledger(connection)
            if dict(current) != dict(snapshot):
                raise StaleCheckpointError("policy head changed during active lease")
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def read(self, *, expected_checkpoint_sha256: str) -> dict:
        _require_digest(expected_checkpoint_sha256, "independently pinned checkpoint")
        connection = self._connect()
        try:
            connection.execute("BEGIN")
            state = self._verify_ledger(connection)
            if state["checkpoint_sha256"] != expected_checkpoint_sha256:
                raise StaleCheckpointError(
                    "stored checkpoint differs from independently pinned checkpoint; possible rollback"
                )
            connection.commit()
            return {"ok": True, **state}
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def advance(self, policy_path: Path, signature_path: Path,
                root_public_key: Path, *,
                expected_root_public_key_sha256: str,
                expected_policy_sha256: str,
                expected_generation: int,
                expected_sequence: int,
                expected_current_sequence: int,
                expected_current_policy_sha256: str,
                expected_checkpoint_sha256: str) -> dict:
        """Advance only after in-module signature verification and transactional CAS."""
        verified = self._verify_policy_files(
            policy_path, signature_path, root_public_key,
            expected_root_public_key_sha256=expected_root_public_key_sha256,
            expected_policy_sha256=expected_policy_sha256,
            expected_generation=expected_generation,
            expected_sequence=expected_sequence,
        )
        return self._advance_verified_policy(
            verified,
            expected_sequence=expected_current_sequence,
            expected_policy_sha256=expected_current_policy_sha256,
            expected_checkpoint_sha256=expected_checkpoint_sha256,
        )

    def _advance_verified_policy(self, verified_policy: dict, *,
                expected_sequence: int,
                expected_policy_sha256: str,
                expected_checkpoint_sha256: str) -> dict:
        """Append exactly one policy revision using transactional CAS semantics."""
        generation, candidate_sequence, candidate_digest, root_fingerprint = _verified_policy_fields(verified_policy)
        _require_digest(expected_policy_sha256, "expected current policy digest")
        _require_digest(expected_checkpoint_sha256, "independently pinned checkpoint")
        if type(expected_sequence) is not int or expected_sequence < 1:
            raise ValueError("expected current sequence must be a positive integer")
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            current = self._verify_ledger(connection)
            if current["checkpoint_sha256"] != expected_checkpoint_sha256:
                raise StaleCheckpointError(
                    "stored checkpoint differs from independently pinned checkpoint; possible rollback"
                )
            if current["sequence"] != expected_sequence or current["policy_sha256"] != expected_policy_sha256:
                raise StaleCheckpointError("compare-and-swap expected state is stale")
            if candidate_sequence != current["sequence"] + 1:
                raise ValueError("candidate policy sequence must advance by exactly one")
            if generation != current["generation"]:
                raise ValueError("trust-root generation change requires a separate rotation protocol")
            if root_fingerprint != current["trust_root_public_key_sha256"]:
                raise ValueError("trust-root fingerprint change requires a separate rotation protocol")
            checkpoint = _checkpoint(generation, candidate_sequence, candidate_digest,
                                     root_fingerprint, current["checkpoint_sha256"])
            connection.execute(
                "INSERT INTO checkpoint_events VALUES (?,?,?,?,?,?)",
                (candidate_sequence, generation, candidate_digest, root_fingerprint,
                 current["checkpoint_sha256"], checkpoint),
            )
            connection.execute(
                "UPDATE checkpoint_head SET sequence=?,policy_sha256=?,checkpoint_sha256=? "
                "WHERE singleton=1 AND sequence=? AND checkpoint_sha256=?",
                (candidate_sequence, candidate_digest, checkpoint,
                 current["sequence"], current["checkpoint_sha256"]),
            )
            if connection.execute("SELECT changes()").fetchone()[0] != 1:
                raise StaleCheckpointError("checkpoint compare-and-swap lost a concurrent race")
            connection.commit()
            return {"ok": True, "generation": generation, "sequence": candidate_sequence,
                    "policy_sha256": candidate_digest,
                    "trust_root_public_key_sha256": root_fingerprint,
                    "previous_checkpoint_sha256": current["checkpoint_sha256"],
                    "checkpoint_sha256": checkpoint,
                    "external_anchor_update_required": True}
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
