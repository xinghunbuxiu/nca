"""Bounded multi-turn dialogue shell; not a general language-understanding claim."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from .cognition import CognitiveRecord, Observation
from .cognitive_cycle import CognitiveCycle
from .intent import classify_intent

SCHEMA_VERSION = 1

class DialogueSession:
    """Append-only local dialogue session with evidence-backed, bounded replies."""
    def __init__(self, session_id: str, cycle=None, record=None, turns=None) -> None:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id must be a non-empty string")
        self.session_id = session_id
        self.cycle = cycle or CognitiveCycle()
        self.record = record or CognitiveRecord()
        self.turns = [dict(turn) for turn in (turns or [])]
        self._validate_turns(self.turns)

    @staticmethod
    def _validate_turns(turns: list[dict[str, Any]]) -> None:
        for index, turn in enumerate(turns, start=1):
            if not isinstance(turn, dict) or set(turn) != {"sequence","turn_id","speaker","content","reply_to"}:
                raise ValueError("invalid dialogue turn")
            if turn["sequence"] != index:
                raise ValueError("dialogue turn sequence must be contiguous")
            if turn["speaker"] not in {"user","assistant"}:
                raise ValueError("invalid dialogue speaker")
            if not all(isinstance(turn[k], str) and turn[k].strip() for k in ("turn_id","content")):
                raise ValueError("turn_id and content must be non-empty strings")
            if turn["reply_to"] is not None and not isinstance(turn["reply_to"], str):
                raise ValueError("reply_to must be a string or null")

    def _append_turn(self, speaker: str, content: str, reply_to: str | None = None) -> str:
        seq = len(self.turns) + 1
        turn_id = f"{self.session_id}:turn:{seq}"
        self.turns.append({"sequence":seq,"turn_id":turn_id,"speaker":speaker,
                           "content":content,"reply_to":reply_to})
        return turn_id

    def _answer_question(self, question: str) -> tuple[str, dict[str, Any]]:
        result = self.cycle.ask(question)
        status = result.get("status","UNKNOWN")
        if status in {"DIRECT","DERIVED"}:
            polarity = result.get("polarity")
            proposition = f"{result.get('subject')} {result.get('relation')} {result.get('object')}"
            answer = "是。" if polarity else "不是。"
            kinds = sorted({p.get("rule",p.get("kind","EVIDENCE")) for p in result.get("proofs",[])})
            return f"根据当前记录，{proposition}：{answer} 依据类型：{', '.join(kinds)}。", result
        if status == "CONFLICT":
            return "现有记录中存在相互冲突的证据，我暂时不能给出确定答案。", result
        return "我还没有足够的已记录信息回答这个问题；目前将其标记为未知，不猜测答案。", result

    @staticmethod
    def _acknowledge_observation(result: dict[str, Any], intent_status: str) -> str:
        if result["new_fact_count"]:
            statements = [f"{x['subject']}—{x['relation']}—{x['object']}" for x in result["parsed"] if x["new"]]
            return "我已把这条输入中的可解析内容记入当前会话知识记录：" + "；".join(statements) + "。"
        if result["parsed_count"]:
            return "这条内容与已有记录重复；我保留了本次观察，不重复增加相同来源的知识项。"
        if intent_status == "AMBIGUOUS":
            return "这句话目前存在歧义，我先保留原文，不把它提升为事实。请补充明确的对象或指代。"
        if intent_status in {"REPORTED","CONDITIONAL","UNCERTAIN"}:
            return "我已保留这条输入，但它带有转述、条件或不确定表达，暂不将其作为已确认事实。"
        return "我已保留这条原始输入，但当前认知模块无法可靠解析其含义；因此不会把它误记为事实。"

    def respond(self, user_text: str) -> dict[str, Any]:
        if not isinstance(user_text,str) or not user_text.strip():
            raise ValueError("user_text must be a non-empty string")
        content = user_text.strip()
        user_id = self._append_turn("user",content)
        self.record.add_observation(Observation.create(
            observation_id=user_id,content=content,source_id=f"dialogue:{self.session_id}"))
        intent = classify_intent(content)
        if intent.status == "QUESTION":
            reply,cognition = self._answer_question(content)
            route = "QUESTION"
        else:
            cognition = self.cycle.observe(content,source=user_id)
            reply = self._acknowledge_observation(cognition,intent.status)
            route = "OBSERVATION"
        assistant_id = self._append_turn("assistant",reply,reply_to=user_id)
        return {"session_id":self.session_id,"user_turn_id":user_id,"assistant_turn_id":assistant_id,
                "route":route,"intent_status":intent.status,"reply":reply,"cognition":cognition,
                "turn_count":len(self.turns),"observation_count":len(self.record.observations),
                "knowledge_count":len(self.cycle.memory.facts)}

    def snapshot(self) -> dict[str, Any]:
        return {"schema_version":SCHEMA_VERSION,"session_id":self.session_id,
                "turns":[dict(t) for t in self.turns],"cognitive_record":self.record.snapshot(),
                "cognitive_cycle":self.cycle.snapshot()}

    @classmethod
    def restore(cls,payload: dict[str, Any]) -> "DialogueSession":
        if not isinstance(payload,dict) or payload.get("schema_version") != SCHEMA_VERSION:
            raise ValueError("unsupported dialogue-session snapshot schema")
        if not isinstance(payload.get("turns"),list):
            raise ValueError("dialogue-session turns must be a list")
        record = CognitiveRecord.restore(payload["cognitive_record"])
        cycle = CognitiveCycle.restore(payload["cognitive_cycle"])
        session = cls(payload.get("session_id"),cycle,record,payload["turns"])
        users = [t for t in session.turns if t["speaker"] == "user"]
        if len(users) != len(record.observations):
            raise ValueError("user turns and raw observations do not match")
        if [t["turn_id"] for t in users] != [o.observation_id for o in record.observations]:
            raise ValueError("raw observations are not aligned with user turns")
        return session

    def save(self,path: str | Path) -> None:
        target=Path(path); target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(json.dumps(self.snapshot(),ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")

    @classmethod
    def load(cls,path: str | Path) -> "DialogueSession":
        return cls.restore(json.loads(Path(path).read_text(encoding="utf-8")))
