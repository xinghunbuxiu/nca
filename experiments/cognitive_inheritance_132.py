"""Prototype 132: inheritance and recombination of non-semantic cognitive structures.

This experiment learns repeated ordered symbol associations from an individual's
own episodes, transmits those structures to an offspring, and composes paths
across parental material. It does not assign meanings to symbols.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from hashlib import sha256
from typing import Iterable, Sequence


def _stable_id(*parts: str) -> str:
    payload = "\\0".join(parts).encode("utf-8")
    return sha256(payload).hexdigest()


@dataclass(frozen=True)
class Experience:
    episode_id: str
    owner_id: str
    symbols: tuple[str, ...]
    mode: str


@dataclass(frozen=True)
class GeneticAllele:
    allele_id: str
    symbols: tuple[str, ...]
    origin_individual_ids: tuple[str, ...]
    origin_episode_ids: tuple[str, ...]
    parent_allele_ids: tuple[str, ...]
    source_kind: str
    transmission_path: tuple[str, ...]


@dataclass(frozen=True)
class InheritedAllele:
    inherited_from: str
    allele: GeneticAllele


@dataclass(frozen=True)
class CohortRound:
    children: tuple["Individual", ...]
    unpaired: tuple["Individual", ...]


class Individual:
    """One isolated cognitive lineage with private episodes and transmissible structures."""

    def __init__(
        self,
        individual_id: str,
        stimulus_inventory: Sequence[str],
        *,
        generation: int = 0,
    ) -> None:
        if not isinstance(individual_id, str) or not individual_id.strip():
            raise ValueError("individual_id must be non-empty")
        inventory = tuple(stimulus_inventory)
        if len(inventory) < 2:
            raise ValueError("stimulus inventory must contain at least two symbols")
        if len(inventory) != len(set(inventory)):
            raise ValueError("stimulus inventory must contain unique symbols")
        if any(not isinstance(symbol, str) or len(symbol) != 1 for symbol in inventory):
            raise ValueError("each stimulus must be exactly one Unicode code point")
        if not isinstance(generation, int) or generation < 0:
            raise ValueError("generation must be a non-negative integer")

        self.individual_id = individual_id
        self.stimulus_inventory = inventory
        self.generation = generation
        self.experiences: list[Experience] = []
        self._episode_ids: set[str] = set()
        self._pair_episode_ids: dict[tuple[str, str], list[str]] = {}
        self._own_alleles: dict[str, GeneticAllele] = {}
        self._inherited_alleles: list[InheritedAllele] = []
        self._recombined_alleles: dict[str, GeneticAllele] = {}

    @property
    def genetic_material(self) -> tuple[GeneticAllele, ...]:
        material = (
            list(self._own_alleles.values())
            + [item.allele for item in self._inherited_alleles]
            + list(self._recombined_alleles.values())
        )
        return tuple(sorted(
            material,
            key=lambda item: (item.allele_id, item.transmission_path),
        ))

    @property
    def inherited_alleles(self) -> tuple[InheritedAllele, ...]:
        return tuple(self._inherited_alleles)

    @property
    def recombined_alleles(self) -> tuple[GeneticAllele, ...]:
        return tuple(sorted(self._recombined_alleles.values(), key=lambda x: x.allele_id))

    @property
    def own_alleles(self) -> tuple[GeneticAllele, ...]:
        return tuple(sorted(self._own_alleles.values(), key=lambda x: x.allele_id))

    def receive_batch(self, batch_id: str, symbols: Sequence[str]) -> Experience:
        """Record simultaneous exposure without inventing order or pair relations."""
        if not isinstance(batch_id, str) or not batch_id.strip():
            raise ValueError("batch_id must be non-empty")
        if batch_id in self._episode_ids:
            raise ValueError(f"duplicate episode_id for individual: {batch_id}")
        batch = tuple(symbols)
        if not batch:
            raise ValueError("stimulus batch must not be empty")
        if len(batch) != len(set(batch)):
            raise ValueError("simultaneous stimulus batch must contain unique symbols")
        unknown = [symbol for symbol in batch if symbol not in self.stimulus_inventory]
        if unknown:
            raise ValueError(f"symbols outside stimulus inventory: {unknown}")
        if any(not isinstance(symbol, str) or len(symbol) != 1 for symbol in batch):
            raise ValueError("each batch stimulus must be exactly one Unicode code point")
        experience = Experience(batch_id, self.individual_id, batch, "SIMULTANEOUS_BATCH")
        self.experiences.append(experience)
        self._episode_ids.add(batch_id)
        return experience

    def observe_sequence(self, episode_id: str, symbols: Sequence[str]) -> Experience:
        """Record an ordered experience; only this mode can induce adjacent-pair patterns."""
        if not isinstance(episode_id, str) or not episode_id.strip():
            raise ValueError("episode_id must be non-empty")
        if episode_id in self._episode_ids:
            raise ValueError(f"duplicate episode_id for individual: {episode_id}")
        sequence = tuple(symbols)
        if len(sequence) < 2:
            raise ValueError("an observation must contain at least two symbols")
        unknown = [symbol for symbol in sequence if symbol not in self.stimulus_inventory]
        if unknown:
            raise ValueError(f"symbols outside stimulus inventory: {unknown}")
        if any(not isinstance(symbol, str) or len(symbol) != 1 for symbol in sequence):
            raise ValueError("each observed symbol must be exactly one Unicode code point")

        experience = Experience(episode_id, self.individual_id, sequence, "ORDERED_SEQUENCE")
        self.experiences.append(experience)
        self._episode_ids.add(episode_id)

        # Only adjacent ordered pairs are recorded. This is an observable sequence
        # pattern, not a semantic, grammatical, causal, or truth claim.
        pairs = set(zip(sequence, sequence[1:]))
        for pair in pairs:
            episode_ids = self._pair_episode_ids.setdefault(pair, [])
            episode_ids.append(episode_id)
            if len(episode_ids) < 2:
                continue
            allele_id = "obs:" + _stable_id(self.individual_id, *pair)
            self._own_alleles[allele_id] = GeneticAllele(
                allele_id=allele_id,
                symbols=pair,
                origin_individual_ids=(self.individual_id,),
                origin_episode_ids=tuple(episode_ids),
                parent_allele_ids=(),
                source_kind="REPEATED_SEQUENCE_ASSOCIATION",
                transmission_path=(self.individual_id,),
            )
        return experience


def _compose(first: GeneticAllele, second: GeneticAllele) -> tuple[str, ...] | None:
    if first.symbols[-1] != second.symbols[0]:
        return None
    combined = first.symbols + second.symbols[1:]
    if len(combined) < 3 or len(set(combined)) != len(combined):
        return None
    return combined


def reproduce(parent_a: Individual, parent_b: Individual, child_id: str) -> Individual:
    """Create one offspring by transmitting both parents' structures and recombining paths."""
    if parent_a.individual_id == parent_b.individual_id:
        raise ValueError("two distinct parents are required")
    if parent_a.stimulus_inventory != parent_b.stimulus_inventory:
        raise ValueError("parents must share the same stimulus inventory")
    if child_id in {parent_a.individual_id, parent_b.individual_id}:
        raise ValueError("child_id must differ from both parents")

    child = Individual(
        child_id,
        parent_a.stimulus_inventory,
        generation=max(parent_a.generation, parent_b.generation) + 1,
    )

    for parent in (parent_a, parent_b):
        for allele in parent.genetic_material:
            transmitted = replace(
                allele,
                transmission_path=allele.transmission_path + (child_id,),
            )
            child._inherited_alleles.append(
                InheritedAllele(inherited_from=parent.individual_id, allele=transmitted)
            )

    material_a = parent_a.genetic_material
    material_b = parent_b.genetic_material
    # Index the second parent's path endpoints. This makes recombination scale
    # with the number of matching joins rather than comparing every allele pair.
    second_by_first: dict[str, list[GeneticAllele]] = {}
    second_by_last: dict[str, list[GeneticAllele]] = {}
    for allele in material_b:
        second_by_first.setdefault(allele.symbols[0], []).append(allele)
        second_by_last.setdefault(allele.symbols[-1], []).append(allele)

    def add_recombined(first: GeneticAllele, second: GeneticAllele) -> None:
        combined = _compose(first, second)
        if combined is None:
            return
        parent_ids = tuple(sorted((first.allele_id, second.allele_id)))
        allele_id = "mix:" + _stable_id(child_id, *parent_ids, *combined)
        origins = tuple(sorted(set(
            first.origin_individual_ids + second.origin_individual_ids
        )))
        episodes = tuple(sorted(set(
            first.origin_episode_ids + second.origin_episode_ids
        )))
        child._recombined_alleles[allele_id] = GeneticAllele(
            allele_id=allele_id,
            symbols=combined,
            origin_individual_ids=origins,
            origin_episode_ids=episodes,
            parent_allele_ids=(first.allele_id, second.allele_id),
            source_kind="RECOMBINED_SEQUENCE_PATH",
            transmission_path=(
                parent_a.individual_id, parent_b.individual_id, child_id
            ),
        )

    for allele_a in material_a:
        for allele_b in second_by_first.get(allele_a.symbols[-1], ()):
            add_recombined(allele_a, allele_b)
        for allele_b in second_by_last.get(allele_a.symbols[0], ()):
            add_recombined(allele_b, allele_a)
    return child


def reproduce_cohort(
    cohort: Sequence[Individual],
    *,
    child_prefix: str,
) -> CohortRound:
    """Pair in input order; preserve an odd unpaired individual instead of discarding it."""
    members = tuple(cohort)
    if not child_prefix.strip():
        raise ValueError("child_prefix must be non-empty")
    if len({item.individual_id for item in members}) != len(members):
        raise ValueError("cohort individual IDs must be unique")
    if members and any(
        item.stimulus_inventory != members[0].stimulus_inventory for item in members
    ):
        raise ValueError("all cohort members must share one stimulus inventory")

    children: list[Individual] = []
    unpaired: list[Individual] = []
    for index in range(0, len(members), 2):
        if index + 1 == len(members):
            unpaired.append(members[index])
            continue
        children.append(reproduce(
            members[index], members[index + 1],
            f"{child_prefix}-{index // 2 + 1}",
        ))
    return CohortRound(tuple(children), tuple(unpaired))


def run_experiment() -> dict:
    """A tiny structural demonstration; the symbols have no supplied meanings."""
    inventory = ("人", "我", "们")
    parent_a = Individual("A", inventory)
    parent_b = Individual("B", inventory)
    parent_a.receive_batch("A-batch", inventory)
    parent_b.receive_batch("B-batch", inventory)
    parent_a.observe_sequence("A-episode-1", ("人", "我"))
    parent_a.observe_sequence("A-episode-2", ("人", "我"))
    parent_b.observe_sequence("B-episode-1", ("我", "们"))
    parent_b.observe_sequence("B-episode-2", ("我", "们"))

    child = reproduce(parent_a, parent_b, "C")
    inherited_before_learning = len(child.inherited_alleles)
    child.observe_sequence("C-episode-1", ("人", "们"))
    child.observe_sequence("C-episode-2", ("人", "们"))

    return {
        "parents": [parent_a.individual_id, parent_b.individual_id],
        "child": child.individual_id,
        "generation": child.generation,
        "inherited_allele_count": inherited_before_learning,
        "recombined_paths": [list(item.symbols) for item in child.recombined_alleles],
        "child_firsthand_episode_ids": [item.episode_id for item in child.experiences],
        "child_own_allele_count": len(child.own_alleles),
        "semantic_meanings_assigned": False,
    }
