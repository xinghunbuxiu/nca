"""Noise-budgeted candidate induction that preserves contradictory observations.

This module does not decide which label is noise. It enumerates candidate
bucket mappings within an explicit mismatch budget and records every mismatch.
"""
from __future__ import annotations

import hashlib
import itertools
import json
from dataclasses import dataclass
from typing import Iterable

from nca.induction import InputOutputExample


@dataclass(frozen=True)
class NoiseTolerantRule:
    rule_id: str
    family: str
    parameters: tuple[int, ...]
    output_map: tuple[tuple[int, str], ...]
    training_example_count: int
    mismatch_indices: tuple[int, ...]

    @property
    def mismatch_count(self) -> int:
        return len(self.mismatch_indices)

    def predict(self, value: int) -> str | None:
        if type(value) is not int:
            raise ValueError("prediction input must be an integer")
        if self.family == "modulo":
            key = value % self.parameters[0]
        elif self.family == "threshold":
            key = int(value > self.parameters[0])
        else:
            raise ValueError("unsupported rule family")
        return dict(self.output_map).get(key)


def _candidate_mappings(
    bucket_outputs: dict[int, set[str]],
):
    keys = tuple(sorted(bucket_outputs))
    choices = tuple(tuple(sorted(bucket_outputs[key])) for key in keys)
    for selected in itertools.product(*choices):
        yield tuple(zip(keys, selected))


def induce_noise_tolerant_rules(
    examples: Iterable[InputOutputExample],
    *,
    max_modulus: int = 6,
    max_mismatches: int = 1,
    max_candidates: int = 10000,
) -> tuple[NoiseTolerantRule, ...]:
    """Enumerate fitting-within-budget rules; never silently relabel examples."""
    rows = tuple(examples)
    if not rows:
        raise ValueError("at least one training example is required")
    if type(max_modulus) is not int or max_modulus < 2:
        raise ValueError("max_modulus must be an integer >= 2")
    if type(max_mismatches) is not int or max_mismatches < 0:
        raise ValueError("max_mismatches must be a non-negative integer")
    if type(max_candidates) is not int or max_candidates < 1:
        raise ValueError("max_candidates must be a positive integer")
    for row in rows:
        row.validate()

    feature_specs: list[tuple[str, tuple[int, ...], list[int]]] = []
    for modulus in range(2, max_modulus + 1):
        feature_specs.append((
            "modulo", (modulus,), [row.input_value % modulus for row in rows]
        ))
    unique_values = sorted({row.input_value for row in rows})
    for cut in unique_values[:-1]:
        feature_specs.append((
            "threshold", (cut,),
            [int(row.input_value > cut) for row in rows],
        ))

    candidates: dict[str, NoiseTolerantRule] = {}
    enumerated_mappings = 0
    for family, parameters, buckets in feature_specs:
        bucket_outputs: dict[int, set[str]] = {}
        for bucket, row in zip(buckets, rows):
            bucket_outputs.setdefault(bucket, set()).add(row.output_value)
        for mapping in _candidate_mappings(bucket_outputs):
            enumerated_mappings += 1
            if enumerated_mappings > max_candidates:
                raise ValueError("candidate enumeration limit exceeded; increase max_candidates explicitly")
            mapping_dict = dict(mapping)
            mismatches = tuple(
                index for index, (bucket, row) in enumerate(zip(buckets, rows))
                if mapping_dict[bucket] != row.output_value
            )
            if len(mismatches) > max_mismatches:
                continue
            identity = {
                "family": family,
                "parameters": parameters,
                "mapping": mapping,
            }
            encoded = json.dumps(identity, ensure_ascii=False, sort_keys=True)
            suffix = hashlib.sha256(encoded.encode("utf-8")).hexdigest()[:12]
            rule_id = f"{family}-{parameters[0]}-{suffix}"
            candidates[rule_id] = NoiseTolerantRule(
                rule_id=rule_id,
                family=family,
                parameters=parameters,
                output_map=mapping,
                training_example_count=len(rows),
                mismatch_indices=mismatches,
            )
    return tuple(sorted(
        candidates.values(),
        key=lambda rule: (rule.mismatch_count, rule.rule_id),
    ))
