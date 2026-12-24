"""Evidence-bounded task recognition and execution for dialogue sessions.

This module handles only three explicit task forms. It never fills missing
evidence with guesses and keeps task execution separate from intent parsing.
"""
from __future__ import annotations

import re
from typing import Any

from .inference import InferenceEngine


_SUMMARY = re.compile(r"^(?:请)?(?:帮我)?(?:总结|概括)(?:一下|当前记录|我们聊的内容|这段对话)?[。！!？?]*$")
_COMPARE = re.compile(r"^(?:请)?(?:帮我)?比较(.+?)(?:和|与)(.+?)(?:的区别|有什么不同)?[。！!？?]*$")
_EXPLAIN_REQUIRES = re.compile(r"^(?:请)?(?:帮我)?(?:解释|说明)(?:一下)?为什么(.+?)需要(.+?)(?:[。！!？?]*)$")
_EXPLAIN_IS_A = re.compile(r"^(?:请)?(?:帮我)?(?:解释|说明)(?:一下)?为什么(.+?)属于(.+?)(?:[。！!？?]*)$")


def recognize_task(text: str) -> dict[str, Any] | None:
    """Recognize narrowly specified task requests without claiming broad NLU."""
    value = text.strip()
    if _SUMMARY.fullmatch(value):
        return {"kind": "SUMMARY"}
    match = _COMPARE.fullmatch(value)
    if match:
        left, right = (part.strip() for part in match.groups())
        if left and right and len(left) <= 80 and len(right) <= 80:
            return {"kind": "COMPARE", "left": left, "right": right}
    for pattern, relation in ((_EXPLAIN_REQUIRES, "REQUIRES"), (_EXPLAIN_IS_A, "IS_A")):
        match = pattern.fullmatch(value)
        if match:
            subject, obj = (part.strip() for part in match.groups())
            if subject and obj and len(subject) <= 80 and len(obj) <= 120:
                return {"kind": "EXPLAIN", "subject": subject, "relation": relation, "object": obj}
    return None


def execute_task(task: dict[str, Any], cycle, record) -> dict[str, Any]:
    """Execute a recognized task only over stored, traceable evidence."""
    kind = task["kind"]
    if kind == "SUMMARY":
        facts = list(cycle.memory.facts)
        observations = list(record.observations)
        unresolved = [
            observation for observation in observations
            if not recognize_task(observation.content)
            and not any(fact.source == observation.observation_id for fact in facts)
        ]
        lines = [f"{fact.subject}—{fact.relation}—{fact.object}" for fact in facts]
        if not lines and not unresolved:
            reply = "当前没有可总结的记录。"
        else:
            sections = []
            if lines:
                sections.append("已记录事实：" + "；".join(lines) + "。")
            if unresolved:
                sections.append(f"另有 {len(unresolved)} 条输入尚未解析为事实，仍保留原文。")
            reply = " ".join(sections)
        return {
            "task": task, "status": "COMPLETED" if facts or unresolved else "EMPTY",
            "facts": [fact.__dict__.copy() for fact in facts],
            "unresolved_observation_count": len(unresolved), "reply": reply,
        }

    if kind == "COMPARE":
        left_facts = [fact for fact in cycle.memory.facts if fact.subject == task["left"]]
        right_facts = [fact for fact in cycle.memory.facts if fact.subject == task["right"]]
        if not left_facts or not right_facts:
            return {
                "task": task, "status": "INSUFFICIENT_EVIDENCE",
                "left_facts": [fact.__dict__.copy() for fact in left_facts],
                "right_facts": [fact.__dict__.copy() for fact in right_facts],
                "reply": f"目前缺少比较“{task['left']}”和“{task['right']}”所需的记录；我不会推测它们的异同。",
            }
        left_values = {(fact.relation, fact.object, fact.polarity) for fact in left_facts}
        right_values = {(fact.relation, fact.object, fact.polarity) for fact in right_facts}
        shared = sorted(left_values & right_values)
        left_only = sorted(left_values - right_values)
        right_only = sorted(right_values - left_values)
        def render(items):
            return "；".join(f"{relation} {obj}{'' if polarity else '（否定）'}" for relation, obj, polarity in items) or "无"
        reply = (
            f"依据当前记录，{task['left']}与{task['right']}的共同记录：{render(shared)}。"
            f"{task['left']}独有记录：{render(left_only)}。"
            f"{task['right']}独有记录：{render(right_only)}。"
        )
        return {
            "task": task, "status": "COMPLETED", "shared": [list(x) for x in shared],
            "left_only": [list(x) for x in left_only], "right_only": [list(x) for x in right_only],
            "left_facts": [fact.__dict__.copy() for fact in left_facts],
            "right_facts": [fact.__dict__.copy() for fact in right_facts], "reply": reply,
        }

    if kind == "EXPLAIN":
        result = InferenceEngine(cycle.memory).query(task["subject"], task["relation"], task["object"])
        if result["status"] == "UNKNOWN":
            reply = "当前记录中没有足够证据解释这个关系；我将其保留为未知，不编造原因。"
        elif result["status"] == "CONFLICT":
            reply = "当前记录对这个关系存在冲突，暂时无法给出一致解释。"
        else:
            proof_lines = []
            for proof in result["proofs"]:
                chain = " → ".join(
                    f"{fact['subject']}—{fact['relation']}—{fact['object']}"
                    for fact in proof["facts"]
                )
                proof_lines.append(chain)
            reply = "当前能给出的解释仅限于以下记录证据：" + "；".join(proof_lines) + "。"
        return {"task": task, "status": result["status"], "proofs": result["proofs"], "reply": reply}

    raise ValueError(f"unsupported task kind: {kind}")
