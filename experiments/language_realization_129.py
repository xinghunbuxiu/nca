"""Prototype 129: deterministic language realization from language-neutral understanding.

This is an isolated research prototype. It does not parse input or infer meaning.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


UNDERSTANDING_STATUSES = {"COMPLETE", "PARTIAL", "AMBIGUOUS", "UNKNOWN"}
REALIZATION_STATUSES = {"REALIZED", "PARTIAL_REALIZATION", "UNREALIZABLE"}
SUPPORTED_PREDICATES = {"吃", "位于"}


@dataclass(frozen=True)
class Entity:
    entity_id: str
    label: str

    def __post_init__(self) -> None:
        if not self.entity_id or not self.label:
            raise ValueError("entity_id and label are required")


@dataclass(frozen=True)
class RoleBinding:
    role: str
    entity_id: str

    def __post_init__(self) -> None:
        if not self.role or not self.entity_id:
            raise ValueError("role and entity_id are required")


@dataclass(frozen=True)
class Relation:
    relation_id: str
    predicate: str
    roles: tuple[RoleBinding, ...]
    polarity: bool = True
    evidence_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.relation_id or not self.predicate:
            raise ValueError("relation_id and predicate are required")
        names = [item.role for item in self.roles]
        if len(names) != len(set(names)):
            raise ValueError("relation role names must be unique")


@dataclass(frozen=True)
class Attribute:
    attribute_id: str
    entity_id: str
    name: str
    value: str
    evidence_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not all((self.attribute_id, self.entity_id, self.name, self.value)):
            raise ValueError("attribute identity, entity, name and value are required")


@dataclass(frozen=True)
class Conflict:
    conflict_id: str
    entity_id: str
    attribute_name: str
    alternatives: tuple[str, ...]
    evidence_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.conflict_id or not self.entity_id or not self.attribute_name:
            raise ValueError("conflict identity, entity and attribute are required")
        if len(self.alternatives) < 2 or any(not item for item in self.alternatives):
            raise ValueError("a conflict needs at least two non-empty alternatives")


@dataclass(frozen=True)
class Uncertainty:
    uncertainty_id: str
    description: str
    evidence_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.uncertainty_id or not self.description:
            raise ValueError("uncertainty identity and description are required")


@dataclass(frozen=True)
class Understanding:
    understanding_id: str
    status: str
    entities: tuple[Entity, ...] = ()
    relations: tuple[Relation, ...] = ()
    attributes: tuple[Attribute, ...] = ()
    conflicts: tuple[Conflict, ...] = ()
    uncertainties: tuple[Uncertainty, ...] = ()
    evidence_refs: tuple[str, ...] = ()
    organization_state: str = "STABLE"

    def __post_init__(self) -> None:
        if not self.understanding_id:
            raise ValueError("understanding_id is required")
        if self.status not in UNDERSTANDING_STATUSES:
            raise ValueError(f"unsupported understanding status: {self.status}")
        entity_ids = [item.entity_id for item in self.entities]
        if len(entity_ids) != len(set(entity_ids)):
            raise ValueError("entity_id values must be unique")
        known = set(entity_ids)
        content_ids = (
            [item.relation_id for item in self.relations]
            + [item.attribute_id for item in self.attributes]
            + [item.conflict_id for item in self.conflicts]
            + [item.uncertainty_id for item in self.uncertainties]
        )
        if len(content_ids) != len(set(content_ids)):
            raise ValueError("understanding content IDs must be unique")
        for relation in self.relations:
            if any(role.entity_id not in known for role in relation.roles):
                raise ValueError("relation role references an unknown entity")
        for item in self.attributes:
            if item.entity_id not in known:
                raise ValueError("attribute references an unknown entity")
        for item in self.conflicts:
            if item.entity_id not in known:
                raise ValueError("conflict references an unknown entity")


@dataclass(frozen=True)
class LanguageRealization:
    text: str
    source_understanding_id: str
    expressed_content_refs: tuple[str, ...]
    omitted_content_refs: tuple[str, ...]
    uncertainty_markers: tuple[str, ...]
    realization_status: str

    def __post_init__(self) -> None:
        if self.realization_status not in REALIZATION_STATUSES:
            raise ValueError("unsupported realization status")


class ChineseLanguageRealizer:
    """A deliberately small, deterministic renderer for explicit structures."""

    def realize(self, understanding: Understanding) -> LanguageRealization:
        if not isinstance(understanding, Understanding):
            raise TypeError("realize expects an Understanding instance")

        if understanding.status == "UNKNOWN":
            return LanguageRealization(
                text="我目前无法理解这部分内容。",
                source_understanding_id=understanding.understanding_id,
                expressed_content_refs=(),
                omitted_content_refs=self._content_ids(understanding),
                uncertainty_markers=("UNKNOWN",),
                realization_status="PARTIAL_REALIZATION",
            )

        entities = {item.entity_id: item for item in understanding.entities}
        conflicts_by_key = {
            (item.entity_id, item.attribute_name): item
            for item in understanding.conflicts
        }
        attributes_by_entity: dict[str, list[Attribute]] = {}
        for item in understanding.attributes:
            if (item.entity_id, item.name) not in conflicts_by_key:
                attributes_by_entity.setdefault(item.entity_id, []).append(item)

        def noun(entity_id: str) -> str:
            label = entities[entity_id].label
            for attribute in sorted(
                attributes_by_entity.get(entity_id, ()),
                key=lambda item: item.attribute_id,
            ):
                if attribute.name in {"颜色", "color"}:
                    label = f"{attribute.value}的{label}"
            return label

        sentences: list[str] = []
        expressed: list[str] = []
        uncertainty_markers: list[str] = []
        unrenderable: list[str] = []

        for relation in sorted(understanding.relations, key=lambda item: item.relation_id):
            roles = {item.role: item.entity_id for item in relation.roles}
            if relation.predicate == "吃" and {"agent", "patient"} <= set(roles):
                subject, patient = noun(roles["agent"]), noun(roles["patient"])
                sentence = f"{subject}{'不' if not relation.polarity else ''}吃{patient}"
            elif relation.predicate == "位于" and {"subject", "location"} <= set(roles):
                subject, location = noun(roles["subject"]), noun(roles["location"])
                sentence = f"{subject}{'不' if not relation.polarity else ''}在{location}"
            else:
                unrenderable.append(relation.relation_id)
                continue
            sentences.append(sentence + "。")
            expressed.append(relation.relation_id)

        for item in sorted(understanding.attributes, key=lambda value: value.attribute_id):
            if (item.entity_id, item.name) in conflicts_by_key:
                continue
            if item.name in {"颜色", "color"} and not any(
                role.entity_id == item.entity_id
                for relation in understanding.relations
                for role in relation.roles
            ):
                sentences.append(f"{noun(item.entity_id)}是{item.value}的。")
                expressed.append(item.attribute_id)
            elif item.name not in {"颜色", "color"}:
                unrenderable.append(item.attribute_id)
            elif any(
                role.entity_id == item.entity_id
                for relation in understanding.relations
                for role in relation.roles
            ):
                expressed.append(item.attribute_id)

        for item in sorted(understanding.conflicts, key=lambda value: value.conflict_id):
            alternatives = "或".join(item.alternatives)
            sentences.append(
                f"{noun(item.entity_id)}的{item.attribute_name}存在冲突：{alternatives}。"
            )
            expressed.append(item.conflict_id)
            uncertainty_markers.append("CONFLICT")

        for item in sorted(understanding.uncertainties, key=lambda value: value.uncertainty_id):
            sentences.append(f"尚不清楚：{item.description}。")
            expressed.append(item.uncertainty_id)
            uncertainty_markers.append("UNCERTAINTY")

        if understanding.status == "PARTIAL":
            uncertainty_markers.append("PARTIAL")
        if understanding.status == "AMBIGUOUS":
            uncertainty_markers.append("AMBIGUOUS")

        if unrenderable:
            uncertainty_markers.append("UNREALIZABLE_CONTENT")
        if not sentences and understanding.status != "UNKNOWN":
            unrenderable.extend(self._content_ids(understanding))

        all_ids = self._content_ids(understanding)
        expressed_unique = tuple(dict.fromkeys(expressed))
        omitted = tuple(item for item in all_ids if item not in set(expressed_unique))
        if unrenderable:
            status = "UNREALIZABLE" if not sentences else "PARTIAL_REALIZATION"
        elif omitted:
            status = "PARTIAL_REALIZATION"
        else:
            status = "REALIZED"

        return LanguageRealization(
            text="".join(sentences) if sentences else "我目前无法用现有表达规则表达这部分认识。",
            source_understanding_id=understanding.understanding_id,
            expressed_content_refs=expressed_unique,
            omitted_content_refs=omitted,
            uncertainty_markers=tuple(dict.fromkeys(uncertainty_markers)),
            realization_status=status,
        )

    @staticmethod
    def _content_ids(understanding: Understanding) -> tuple[str, ...]:
        return tuple(
            [item.relation_id for item in understanding.relations]
            + [item.attribute_id for item in understanding.attributes]
            + [item.conflict_id for item in understanding.conflicts]
            + [item.uncertainty_id for item in understanding.uncertainties]
        )


__all__ = [
    "Attribute", "ChineseLanguageRealizer", "Conflict", "Entity",
    "LanguageRealization", "Relation", "RoleBinding", "Understanding",
    "Uncertainty",
]
