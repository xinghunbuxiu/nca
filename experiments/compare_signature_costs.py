"""Compare HMAC-SHA256 and Ed25519 costs on the current CI machine.

Measurements are descriptive only: hardware, Python, package builds, and load vary.
"""
import base64
import hashlib
import hmac
import json
import platform
import statistics
import time
from pathlib import Path

import cryptography
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey


def _median_ns_per_item(operation, rounds=5, iterations=500):
    samples = []
    operation()  # warm-up
    for _ in range(rounds):
        started = time.perf_counter_ns()
        operation()  # process one prebuilt batch
        samples.append((time.perf_counter_ns() - started) / iterations)
    return round(statistics.median(samples), 1)


def evaluate(iterations=500, rounds=5):
    shared_secret = b"nca-hmac-benchmark-secret-32bytes"
    private_key = Ed25519PrivateKey.generate()
    public_key = private_key.public_key()
    public_bytes = public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    messages = [
        json.dumps(
            {"source_id": "publisher-A", "sequence": index,
             "payload": {"fact": "Earth is a planet"}},
            ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        ).encode("utf-8")
        for index in range(iterations)
    ]
    hmac_signatures = [hmac.new(shared_secret, msg, hashlib.sha256).digest()
                       for msg in messages]
    ed_signatures = [private_key.sign(msg) for msg in messages]

    def hmac_sign():
        for msg in messages:
            hmac.new(shared_secret, msg, hashlib.sha256).digest()

    def ed_sign():
        for msg in messages:
            private_key.sign(msg)

    def hmac_verify():
        for msg, signature in zip(messages, hmac_signatures):
            actual = hmac.new(shared_secret, msg, hashlib.sha256).digest()
            if not hmac.compare_digest(actual, signature):
                raise AssertionError("HMAC benchmark verification failed")

    def ed_verify():
        for msg, signature in zip(messages, ed_signatures):
            public_key.verify(signature, msg)

    hmac_hex = hmac_signatures[0].hex()
    ed_b64 = base64.b64encode(ed_signatures[0]).decode("ascii")
    base = {
        "schema_version": 1,
        "source_id": "publisher-A",
        "key_id": "key-A1",
        "sequence": 1,
        "issued_at": "2026-02-01",
        "payload_json": '{"fact":"Earth is a planet"}',
        "payload_sha256": hashlib.sha256(b'{"fact":"Earth is a planet"}').hexdigest(),
        "previous_hash": None,
    }
    hmac_envelope = {**base, "mac_sha256": hmac_hex}
    ed_envelope = {**base, "signature_b64": ed_b64}

    return {
        "milestone": "NCA-1.5g",
        "environment": {
            "python": platform.python_version(),
            "cryptography": cryptography.__version__,
            "platform": platform.platform(),
        },
        "protocol": {
            "iterations_per_sample": iterations,
            "rounds": rounds,
            "statistic": "median nanoseconds per signed or verified message, measured over a prebuilt batch",
        },
        "median_ns_per_message": {
            "hmac_sha256_sign": _median_ns_per_item(hmac_sign, rounds, iterations),
            "ed25519_sign": _median_ns_per_item(ed_sign, rounds, iterations),
            "hmac_sha256_verify": _median_ns_per_item(hmac_verify, rounds, iterations),
            "ed25519_verify": _median_ns_per_item(ed_verify, rounds, iterations),
        },
        "storage_bytes": {
            "hmac_digest_binary": len(hmac_signatures[0]),
            "ed25519_signature_binary": len(ed_signatures[0]),
            "hmac_signature_hex_text": len(hmac_hex.encode("ascii")),
            "ed25519_signature_base64_text": len(ed_b64.encode("ascii")),
            "hmac_envelope_compact_json": len(json.dumps(
                hmac_envelope, ensure_ascii=False, sort_keys=True,
                separators=(",", ":")).encode("utf-8")),
            "ed25519_envelope_compact_json": len(json.dumps(
                ed_envelope, ensure_ascii=False, sort_keys=True,
                separators=(",", ":")).encode("utf-8")),
            "ed25519_public_key_raw": len(public_bytes),
            "shared_hmac_secret_bytes": len(shared_secret),
        },
        "interpretation_limits": [
            "This is a microbenchmark on one CI runner, not a hardware-independent ranking.",
            "Both schemes authenticate the same prebuilt message bytes; application I/O and key storage are excluded.",
            "The HMAC verifier must know the shared secret; Ed25519 verifiers need only the public key.",
            "The benchmark does not compare security strength or prove claims true.",
        ],
    }


def main():
    result = evaluate()
    output = Path("experiments/results/nca_1_5g_signature_costs.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
