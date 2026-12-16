"""Prototype 120: compare native role structures without normalizing them."""
from dataclasses import asdict, dataclass
import json

from nca.language_understanding import SentenceUnderstandingModel


@dataclass(frozen=True)
class FrameRoleObservation:
    sentence: str
    frame_kind: str
    predicate: str
    role_names: tuple[str, ...]
    role_values: tuple[str | None, ...]
    polarity: bool
    modifiers: tuple[str, ...]
    temporal: str | None
    aspect: str | None

    @property
    def structural_signature(self) -> tuple[str, ...]:
        return self.role_names


def observe(sentence: str, model: SentenceUnderstandingModel | None = None) -> FrameRoleObservation:
    parser = model or SentenceUnderstandingModel()
    result = parser.understand(sentence)
    if result.status != "UNDERSTOOD" or len(result.frames) != 1:
        raise ValueError(f"sentence is not one fully supported frame: {sentence}")
    frame = result.frames[0]
    return FrameRoleObservation(
        sentence=sentence,
        frame_kind=frame.kind,
        predicate=frame.predicate,
        role_names=tuple(name for name, _ in frame.roles),
        role_values=tuple(value for _, value in frame.roles),
        polarity=frame.polarity,
        modifiers=frame.modifiers,
        temporal=frame.temporal,
        aspect=frame.aspect,
    )


def run_experiment() -> dict:
    observations = [
        observe("我爱你"),
        observe("我帮助你"),
        observe("我很高兴"),
    ]
    return {
        "observations": [asdict(item) | {"structural_signature": item.structural_signature} for item in observations],
        "same_role_signature": len({item.structural_signature for item in observations}) == 1,
        "interpretation": "Native role labels differ; equal or similar slot counts do not establish a shared deep semantic structure.",
    }


if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2))