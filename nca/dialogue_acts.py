"""Evidence-preserving dialogue-act cue extraction.

This module exposes observable lexical/structural cues, not a semantic classifier.
Overlapping cues remain multi-label; it never forces a single act when evidence overlaps.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import re
from typing import Iterable


@dataclass(frozen=True)
class ActCue:
    label: str
    matched_text: str
    start: int
    end: int
    rule_id: str


_RULES: tuple[tuple[str, str, str], ...] = (
    ("QUESTION", r"(?:为什么|怎么|如何|谁|哪里|何时|什么|哪些|哪种|哪类|哪一个|多少|几个|是否|吗|呢|[？?])", "q-word-or-punctuation"),
    ("CORRECTION", r"(?:不对|更正|纠正|说错了|不准确|有误|我刚才说错了|前面.*?(?:不对|说错了|不准确))", "explicit-repair-marker"),
    ("SUPPLEMENT", r"(?:另外|补充|还有|除此之外|同时|此外)", "additive-discourse-marker"),
    ("NEGATION", r"(?:不是|并非|没有|不属于|不需要|并没有)", "negation-marker"),
    ("REQUEST", r"(?:请|帮我|麻烦|能否|可以.*吗|请问)", "request-marker"),
    ("UNCERTAINTY", r"(?:可能|也许|或许|不确定|大概|似乎|据传)", "uncertainty-marker"),
    ("REPORTED", r"(?:有人说|据说|据报道|据媒体报道|报道称|听说)", "reported-speech-marker"),
    ("ACKNOWLEDGEMENT", r"^(?:好的|好吧|明白|收到|知道了|嗯|哦|是的|没问题)[。！!，,]?$", "acknowledgement-form"),
)


def extract_dialogue_act_cues(text: str) -> dict:
    """Return all matched act cues with offsets; overlapping acts are intentionally retained."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    cues: list[ActCue] = []
    for label, pattern, rule_id in _RULES:
        for match in re.finditer(pattern, text):
            cues.append(ActCue(label, match.group(0), match.start(), match.end(), rule_id))
    cues.sort(key=lambda cue: (cue.start, cue.end, cue.label, cue.rule_id))
    labels = sorted({cue.label for cue in cues})
    if not labels:
        status = "NO_CUE"
    elif len(labels) == 1:
        status = "SINGLE_LABEL_CUE"
    else:
        status = "OVERLAPPING_CUES"
    return {
        "status": status,
        "labels": labels,
        "cues": [asdict(cue) for cue in cues],
        "interpretation": "surface cues only; not adjudicated semantic dialogue acts",
    }
