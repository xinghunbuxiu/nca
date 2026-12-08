"""Strict, dependency-free validation for NCA Capability Manifest v0.1.

A Capability is a logical contract, not a process, service, container, or host.
This module validates declarations; it does not load entrypoints or execute code.
"""
from __future__ import annotations

import json
import re
from typing import Any

SCHEMA_ID = "NCA-CAPABILITY-MANIFEST"
SCHEMA_VERSION = "0.1.0"
ID_RE = re.compile(r"^[a-z][a-z0-9]*(?:[.-][a-z0-9]+)*$")
SEMVER_RE = re.compile(
    r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    r"(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$"
)
ENTRYPOINT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.]*:[A-Za-z_][A-Za-z0-9_]*$")
DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")

TOP_FIELDS = {
    "schema", "schema_version", "capability_id", "capability_type", "version",
    "contract_version", "title", "description", "tags", "inputs", "outputs",
    "execution", "resources", "security", "runtime",
}
REQUIRED_TOP_FIELDS = TOP_FIELDS - {"tags"}
EXECUTION_FIELDS = {
    "determinism", "side_effects", "retry_safety", "default_timeout_ms"
}
RESOURCE_FIELDS = {
    "max_memory_mb", "max_cpu_cores", "max_parallelism", "requires_gpu"
}
SECURITY_FIELDS = {"data_classification", "network_access", "filesystem_access"}
RUNTIME_FIELDS = {"language", "version_range", "entrypoint", "implementation_digest"}

ENUMS = {
    "determinism": {"DETERMINISTIC", "CONDITIONALLY_DETERMINISTIC", "NONDETERMINISTIC"},
    "side_effects": {"PURE", "READ_ONLY", "IDEMPOTENT_WRITE", "NON_IDEMPOTENT_WRITE"},
    "retry_safety": {"SAFE", "SAFE_WITH_IDEMPOTENCY_KEY", "UNSAFE"},
    "data_classification": {"PUBLIC", "INTERNAL", "PRIVATE", "RESTRICTED"},
    "network_access": {"NONE", "ALLOWLISTED", "UNRESTRICTED"},
    "filesystem_access": {"NONE", "READ_ONLY", "READ_WRITE"},
}


class CapabilityManifestError(ValueError):
    """Raised when a capability manifest violates the v0.1 contract."""


def _fail(path: str, message: str) -> None:
    raise CapabilityManifestError(f"{path}: {message}")


def _object(value: Any, path: str, required: set[str], allowed: set[str]) -> dict:
    if not isinstance(value, dict):
        _fail(path, "must be an object")
    if any(not isinstance(key, str) for key in value):
        _fail(path, "object keys must be strings")
    missing = required - value.keys()
    extra = value.keys() - allowed
    if missing:
        _fail(path, f"missing fields: {', '.join(sorted(missing))}")
    if extra:
        _fail(path, f"unknown fields: {', '.join(sorted(extra))}")
    return value


def _string(value: Any, path: str, *, minimum: int = 1, maximum: int = 2000) -> None:
    if not isinstance(value, str) or len(value) < minimum or len(value) > maximum:
        _fail(path, f"must be a string with length {minimum}..{maximum}")
    if minimum > 0 and not value.strip():
        _fail(path, "must not be blank")


def _integer(value: Any, path: str, *, minimum: int, maximum: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        _fail(path, f"must be an integer in range {minimum}..{maximum}")


def _enum(value: Any, path: str, choices: set[str]) -> None:
    if not isinstance(value, str) or value not in choices:
        _fail(path, f"must be one of {', '.join(sorted(choices))}")


def _validate_io(value: Any, path: str) -> None:
    row = _object(value, path, {"schema_ref"}, {"schema_ref", "media_type"})
    _string(row["schema_ref"], path + ".schema_ref", maximum=500)
    if "media_type" in row:
        _string(row["media_type"], path + ".media_type", maximum=120)


def validate_manifest(value: Any) -> dict:
    """Validate and return a v0.1 manifest without mutating it."""
    row = _object(value, "manifest", REQUIRED_TOP_FIELDS, TOP_FIELDS)
    if row["schema"] != SCHEMA_ID:
        _fail("schema", "unsupported schema identifier")
    if row["schema_version"] != SCHEMA_VERSION:
        _fail("schema_version", f"unsupported version: {row['schema_version']!r}")

    for field, maximum in (("capability_id", 120), ("capability_type", 80)):
        text = row[field]
        if not isinstance(text, str) or len(text) > maximum or not ID_RE.fullmatch(text):
            _fail(field, "must be a lowercase capability identifier")
    for field in ("version", "contract_version"):
        text = row[field]
        if not isinstance(text, str) or not SEMVER_RE.fullmatch(text):
            _fail(field, "must be a semantic version")
    _string(row["title"], "title", maximum=160)
    _string(row["description"], "description", maximum=2000)

    if "tags" in row:
        tags = row["tags"]
        if not isinstance(tags, list) or len(tags) > 32:
            _fail("tags", "must be an array with at most 32 entries")
        seen = set()
        for index, tag in enumerate(tags):
            if not isinstance(tag, str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,39}", tag):
                _fail(f"tags[{index}]", "invalid tag")
            if tag in seen:
                _fail("tags", "duplicate tag")
            seen.add(tag)

    _validate_io(row["inputs"], "inputs")
    _validate_io(row["outputs"], "outputs")

    execution = _object(row["execution"], "execution", EXECUTION_FIELDS, EXECUTION_FIELDS)
    for field in ("determinism", "side_effects", "retry_safety"):
        _enum(execution[field], "execution." + field, ENUMS[field])
    _integer(execution["default_timeout_ms"], "execution.default_timeout_ms",
             minimum=1, maximum=86_400_000)
    if execution["side_effects"] == "NON_IDEMPOTENT_WRITE" and execution["retry_safety"] == "SAFE":
        _fail("execution.retry_safety",
              "NON_IDEMPOTENT_WRITE cannot be SAFE without an idempotency-key contract")

    resources = _object(row["resources"], "resources",
                        {"max_memory_mb", "max_parallelism"}, RESOURCE_FIELDS)
    _integer(resources["max_memory_mb"], "resources.max_memory_mb",
             minimum=1, maximum=1_048_576)
    _integer(resources["max_parallelism"], "resources.max_parallelism",
             minimum=1, maximum=100_000)
    if "max_cpu_cores" in resources:
        cores = resources["max_cpu_cores"]
        if isinstance(cores, bool) or not isinstance(cores, (int, float)) or not 0 < cores <= 1024:
            _fail("resources.max_cpu_cores", "must be a number in range (0, 1024]")
    if "requires_gpu" in resources and not isinstance(resources["requires_gpu"], bool):
        _fail("resources.requires_gpu", "must be a boolean")

    security = _object(row["security"], "security", SECURITY_FIELDS, SECURITY_FIELDS)
    for field in SECURITY_FIELDS:
        _enum(security[field], "security." + field, ENUMS[field])

    runtime = _object(row["runtime"], "runtime",
                      {"language", "version_range", "entrypoint"}, RUNTIME_FIELDS)
    _string(runtime["language"], "runtime.language", maximum=32)
    if not re.fullmatch(r"[a-z][a-z0-9+#.-]{0,31}", runtime["language"]):
        _fail("runtime.language", "invalid language identifier")
    _string(runtime["version_range"], "runtime.version_range", maximum=100)
    if (not isinstance(runtime["entrypoint"], str) or len(runtime["entrypoint"]) > 240
            or not ENTRYPOINT_RE.fullmatch(runtime["entrypoint"])):
        _fail("runtime.entrypoint", "must use module.path:callable syntax (max 240 characters)")
    if "implementation_digest" in runtime and (
        not isinstance(runtime["implementation_digest"], str)
        or not DIGEST_RE.fullmatch(runtime["implementation_digest"])
    ):
        _fail("runtime.implementation_digest", "must be sha256:<64 lowercase hex characters>")

    return row


def loads_manifest(data: str | bytes) -> dict:
    """Parse JSON while rejecting duplicate keys and non-finite numeric values."""
    def pairs_no_duplicates(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise CapabilityManifestError(f"duplicate object key: {key}")
            result[key] = value
        return result

    def reject_constant(value):
        raise CapabilityManifestError(f"non-finite JSON number is forbidden: {value}")

    try:
        parsed = json.loads(data, object_pairs_hook=pairs_no_duplicates,
                            parse_constant=reject_constant)
    except CapabilityManifestError:
        raise
    except (TypeError, ValueError, UnicodeDecodeError) as exc:
        raise CapabilityManifestError(f"invalid JSON: {exc}") from exc
    return validate_manifest(parsed)
