"""Bounded multi-turn dialogue shell; not a general language-understanding claim."""
from __future__ import annotations
import json
from copy import deepcopy
import re
from pathlib import Path
from typing import Any
from .cognition import CognitiveRecord, Observation
from .cognitive_cycle import CognitiveCycle
from .intent import classify_intent
from .dialogue_acts import extract_dialogue_act_cues
from .dialogue_act_relations import (link_dialogue_act_evidence,
                                     bind_replacement_evidence)
from .repair_episodes import RepairEpisodeRegistry
from .clarification_episodes import ClarificationEpisodeRegistry
from .facts import Fact, is_correction_prefix, parse_sentence
from .tasks import execute_task, recognize_task
from .references import (ObservationReference, ObservationReferenceResolver,
                         FactReference, FactReferenceResolver)
from .derived_facts import DerivedFactArchive
from .derivation_graph import DerivationGraph
from .derivation_query import DerivationQueryEngine
from .answer_organizer import organize_answer, organize_context_resolution

SCHEMA_VERSION = 1
_ANAPHORIC_QUESTION = re.compile(
    r"^(?:那|那么)?(它们|他们|她们|它|他|她)(?=需要|不需要|属于|位于|出生于)(.+)$"
)
_TARGETED_LOCATION_CORRECTION = re.compile(
    r"^(?:刚才|前面)(?P<subject>(?:(?!的)[\u4e00-\u9fffA-Za-z0-9]){1,20})(?:的)?"
    r"(?P<relation>位置|所在地)(?:说错了|不准确)[，,]?"
    r"(?:它|该对象)?(?:应该|应当|现在)?位于(?P<object>[^。！？!?；;]+)[。！？!?；;]?$"
)
_HISTORICAL_SUBJECT_CORRECTION = re.compile(
    r"^(?:前面|刚才)关于(?P<subject>[\u4e00-\u9fffA-Za-z0-9]{1,20})的"
    r"(?P<reference>说法|结论|记录)(?:不对|说错了|不准确)[，,]?"
    r"(?:它|该(?:说法|结论|记录))?(?:应该|应当|实际)?位于(?P<object>[^。！？!?；;]+)[。！？!?；;]?$"
)

class DialogueSession:
    """Append-only local dialogue session with evidence-backed, bounded replies."""
    def __init__(self, session_id: str, cycle=None, record=None, turns=None, pending_correction=None, context_focus=None, topic_contexts=None, pending_dialogue_repair=None, repair_registry=None, derived_fact_archive=None, derivation_graph=None, pending_clarification=None, clarification_registry=None) -> None:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("session_id must be a non-empty string")
        self.session_id = session_id
        self.cycle = cycle or CognitiveCycle()
        self.record = record or CognitiveRecord()
        self.derived_fact_archive = (
            DerivedFactArchive.restore(derived_fact_archive, self.cycle.memory)
            if isinstance(derived_fact_archive, dict)
            else DerivedFactArchive(session_id)
        )
        self.derivation_graph = (
            DerivationGraph.restore(derivation_graph, self.cycle.memory)
            if isinstance(derivation_graph, dict)
            else DerivationGraph(session_id)
        )
        if self.derivation_graph.session_id != session_id:
            raise ValueError("derivation graph must belong to the dialogue session")
        self.turns = deepcopy(turns or [])
        self.pending_correction = deepcopy(pending_correction) if pending_correction is not None else None
        self.pending_clarification = deepcopy(pending_clarification) if pending_clarification is not None else None
        self.clarification_registry = (ClarificationEpisodeRegistry.restore(clarification_registry)
                                       if isinstance(clarification_registry, dict)
                                       else ClarificationEpisodeRegistry(session_id))
        if self.clarification_registry.session_id != session_id:
            raise ValueError("clarification registry must belong to the dialogue session")
        self.pending_dialogue_repair = (deepcopy(pending_dialogue_repair)
                                        if pending_dialogue_repair is not None else None)
        self.repair_registry = (RepairEpisodeRegistry.restore(repair_registry)
                                if isinstance(repair_registry, dict)
                                else RepairEpisodeRegistry(session_id))
        if repair_registry is None and self.pending_dialogue_repair is not None:
            self.repair_registry.open(
                self.pending_dialogue_repair["cue_turn_id"],
                self.pending_dialogue_repair["cue_text"],
                self.pending_dialogue_repair["cue_trace"])
        self.context_focus = deepcopy(context_focus) if context_focus is not None else None
        self.topic_contexts = deepcopy(topic_contexts) if topic_contexts is not None else {}
        if not isinstance(self.topic_contexts, dict):
            raise ValueError("topic contexts must be a subject-keyed object")
        if self.context_focus is not None and (not isinstance(self.context_focus.get("subject"), str) or not self.context_focus["subject"].strip() or not isinstance(self.context_focus.get("anchor_turn_id"), str)):
            raise ValueError("context focus must contain a subject and anchor turn id")
        if self.pending_clarification is not None:
            pending = self.pending_clarification
            if (not isinstance(pending, dict)
                    or set(pending) != {"original_question", "cue_turn_id", "candidate_subjects"}
                    or not isinstance(pending.get("original_question"), str)
                    or not isinstance(pending.get("cue_turn_id"), str)
                    or not isinstance(pending.get("candidate_subjects"), list)
                    or any(not isinstance(x, str) or not x.strip()
                           for x in pending.get("candidate_subjects", []))):
                raise ValueError("pending clarification must contain its original question and candidates")
            cue = next((turn for turn in self.turns
                        if turn["turn_id"] == pending["cue_turn_id"]
                        and turn["speaker"] == "user"), None)
            if cue is None or cue["content"] != pending["original_question"]:
                raise ValueError("pending clarification must match its immutable question turn")
            if _ANAPHORIC_QUESTION.fullmatch(pending["original_question"].strip().rstrip("？?。")) is None:
                raise ValueError("pending clarification must preserve a supported anaphoric question")
            episode = self.clarification_registry.get_open_for_cue(pending["cue_turn_id"])
            if episode is None and clarification_registry is None:
                self.clarification_registry.open(
                    pending["cue_turn_id"], pending["original_question"],
                    pending["candidate_subjects"])
                episode = self.clarification_registry.get_open_for_cue(pending["cue_turn_id"])
            if (episode is None
                    or episode["original_question"] != pending["original_question"]
                    or episode["candidate_subjects"] != pending["candidate_subjects"]):
                raise ValueError("pending clarification must match an open lifecycle episode")
        elif self.clarification_registry.pending():
            raise ValueError("open clarification episode must match pending clarification state")
        if self.pending_correction is not None:
            ordinal = self.pending_correction.get("ordinal")
            if not isinstance(ordinal, int) or isinstance(ordinal, bool) or ordinal < 1:
                raise ValueError("pending correction ordinal must be a positive integer")
        if self.pending_dialogue_repair is not None:
            repair = self.pending_dialogue_repair
            if (not isinstance(repair, dict)
                    or set(repair) != {"cue_turn_id", "cue_text", "cue_trace"}
                    or not isinstance(repair.get("cue_turn_id"), str)
                    or not isinstance(repair.get("cue_text"), str)
                    or not isinstance(repair.get("cue_trace"), dict)):
                raise ValueError("pending dialogue repair must contain its cue turn and evidence")
            cue_turn = next((turn for turn in self.turns
                             if turn["turn_id"] == repair["cue_turn_id"]
                             and turn["speaker"] == "user"), None)
            if cue_turn is None or cue_turn["content"] != repair["cue_text"]:
                raise ValueError("pending dialogue repair must match its immutable cue observation")
            if "CORRECTION" not in repair["cue_trace"].get("labels", []):
                raise ValueError("pending dialogue repair must contain a correction cue")
            if repair["cue_trace"] != extract_dialogue_act_cues(repair["cue_text"]):
                raise ValueError("pending dialogue repair cue trace must match its immutable text")
        self._validate_turns(self.turns)
        user_turns = {turn["turn_id"]: turn for turn in self.turns if turn["speaker"] == "user"}
        for episode in self.repair_registry.episodes:
            cue = user_turns.get(episode["cue_turn_id"])
            if (cue is None or cue["content"] != episode["cue_text"]
                    or episode["cue_trace"] != extract_dialogue_act_cues(episode["cue_text"])):
                raise ValueError("repair episode cue must match immutable dialogue evidence")
        if self.pending_dialogue_repair is not None:
            matching = [item for item in self.repair_registry.pending()
                        if item["cue_turn_id"] == self.pending_dialogue_repair["cue_turn_id"]]
            if len(matching) != 1:
                raise ValueError("pending dialogue repair must reference one open repair episode")
        if self.context_focus is not None and not self._context_focus_has_active_anchor():
            raise ValueError("context focus must reference a user turn with active subject evidence")
        for subject, focus in self.topic_contexts.items():
            if not isinstance(subject, str) or not subject.strip() or not isinstance(focus, dict) or focus.get("subject") != subject:
                raise ValueError("topic context registry key must match its subject")
            current = self.context_focus
            self.context_focus = focus
            valid = self._context_focus_has_active_anchor()
            self.context_focus = current
            if not valid:
                raise ValueError("topic context registry contains stale or invalid evidence")

    @staticmethod
    def _fact_reference(fact: Fact) -> dict[str, Any]:
        """Stable, content-addressable identity for one active fact in a topic context."""
        return {"subject": fact.subject, "relation": fact.relation,
                "object": fact.object, "polarity": fact.polarity,
                "source": fact.source, "evidence": fact.evidence}

    def _make_context_focus(self, subject: str, anchor_turn_id: str) -> dict[str, Any]:
        evidence = [self._fact_reference(fact) for fact in self.cycle.memory.facts
                    if fact.subject == subject]
        evidence.sort(key=lambda item: (item["relation"], item["object"],
                                        item["polarity"], item["source"], item["evidence"]))
        return {"subject": subject, "anchor_turn_id": anchor_turn_id,
                "fact_refs": evidence}

    def _context_focus_has_active_anchor(self) -> bool:
        """Validate topic focus against its exact user turn and active fact identities."""
        if self.context_focus is None:
            return False
        anchor = self.context_focus["anchor_turn_id"]
        subject = self.context_focus["subject"]
        if not any(turn["turn_id"] == anchor and turn["speaker"] == "user" for turn in self.turns):
            return False
        active = [fact for fact in self.cycle.memory.facts if fact.subject == subject]
        if not active or not any(fact.source == anchor for fact in active):
            return False
        stored_refs = self.context_focus.get("fact_refs")
        if stored_refs is None:
            # Older schema-1 snapshots stored only subject and anchor.
            return True
        if not isinstance(stored_refs, list) or not stored_refs:
            return False
        active_refs = {json.dumps(self._fact_reference(fact), ensure_ascii=False, sort_keys=True)
                       for fact in active}
        if any(not isinstance(item, dict) for item in stored_refs):
            return False
        stored = [json.dumps(item, ensure_ascii=False, sort_keys=True)
                  for item in stored_refs]
        if len(stored) != len(set(stored)) or set(stored) != active_refs:
            return False
        selected = self.context_focus.get("selected_fact_ref")
        if selected is not None:
            if not isinstance(selected, dict):
                return False
            selected_key = json.dumps(selected, ensure_ascii=False, sort_keys=True)
            if selected_key not in active_refs:
                return False
        object_focus = self.context_focus.get("object_focus")
        if object_focus is not None:
            if (selected is not None or not isinstance(object_focus, dict)
                    or set(object_focus) != {"object", "fact_refs"}
                    or not isinstance(object_focus.get("object"), str)
                    or not object_focus["object"].strip()):
                return False
            expected = {json.dumps(self._fact_reference(fact), ensure_ascii=False, sort_keys=True)
                        for fact in active if fact.object == object_focus["object"]}
            refs = object_focus.get("fact_refs")
            if not isinstance(refs, list) or not refs or any(not isinstance(item, dict) for item in refs):
                return False
            actual = {json.dumps(item, ensure_ascii=False, sort_keys=True) for item in refs}
            if not expected or actual != expected or len(refs) != len(actual):
                return False
        return True

    @staticmethod
    def _validate_turns(turns: list[dict[str, Any]]) -> None:
        if len(turns) % 2:
            raise ValueError("dialogue snapshot must contain complete user/assistant turn pairs")
        seen_ids: set[str] = set()
        for index, turn in enumerate(turns, start=1):
            if not isinstance(turn, dict) or set(turn) != {"sequence","turn_id","speaker","content","reply_to"}:
                raise ValueError("invalid dialogue turn")
            if turn["sequence"] != index:
                raise ValueError("dialogue turn sequence must be contiguous")
            expected_speaker = "user" if index % 2 else "assistant"
            if turn["speaker"] != expected_speaker:
                raise ValueError("dialogue turns must alternate user and assistant")
            if not all(isinstance(turn[k], str) and turn[k].strip() for k in ("turn_id","content")):
                raise ValueError("turn_id and content must be non-empty strings")
            if turn["turn_id"] in seen_ids:
                raise ValueError("dialogue turn ids must be unique")
            seen_ids.add(turn["turn_id"])
            if index % 2:
                if turn["reply_to"] is not None:
                    raise ValueError("user turns must not reply to another turn")
            else:
                if turn["reply_to"] != turns[index - 2]["turn_id"]:
                    raise ValueError("assistant turn must reply to its immediately preceding user turn")

    def _append_turn(self, speaker: str, content: str, reply_to: str | None = None) -> str:
        seq = len(self.turns) + 1
        turn_id = f"{self.session_id}:turn:{seq}"
        self.turns.append({"sequence":seq,"turn_id":turn_id,"speaker":speaker,
                           "content":content,"reply_to":reply_to})
        return turn_id

    def _resolve_observation_reference(self, text: str, previous_user_turn) -> dict[str, Any]:
        """Recognize only explicit ordinal and immediate-prior observation references."""
        ordinal_match = re.search(r"第([0-9]+|[一二三四五六七八九十])(?:条|个)?(?:记录|观察|输入)", text)
        if ordinal_match:
            token = ordinal_match.group(1)
            numbers = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
                       "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
            ordinal = int(token) if token.isdigit() else numbers[token]
            reference = ObservationReference("ORDINAL", ordinal=ordinal)
        elif re.search(r"(?:刚才|上一条|前面那条)(?:记录|观察|输入)?", text):
            if previous_user_turn is None:
                return {"status": "NOT_FOUND", "reference": {"kind": "ANCHORED"},
                        "candidates": []}
            reference = ObservationReference(
                "ANCHORED", anchor_observation_id=previous_user_turn["turn_id"])
        else:
            return {"status": "NOT_APPLICABLE", "candidates": []}
        resolver = ObservationReferenceResolver(
            self.record.observations[:-1], self.cycle.memory.all_facts, self.cycle.events)
        return resolver.resolve(reference).to_dict()

    def _ordinal_correction_request(self, text: str):
        match = re.fullmatch(
            r"第([0-9]+|[一二三四五六七八九十])(?:条|个)(?:事实|结论|知识项)(?:不对|错了|有误)[。！？!?]?",
            text.strip(),
        )
        if match is None:
            return None
        token = match.group(1)
        numbers = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
                   "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
        return int(token) if token.isdigit() else numbers[token]

    def _resolve_fact_reference(self, text: str) -> dict[str, Any]:
        """Resolve an explicit ordinal fact/claim against the immutable archive."""
        match = re.search(r"第([0-9]+|[一二三四五六七八九十])(?:条|个)?(?:事实|结论|知识项)", text)
        if match is None:
            return {"status": "NOT_APPLICABLE", "candidates": []}
        token = match.group(1)
        numbers = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
                   "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
        ordinal = int(token) if token.isdigit() else numbers[token]
        resolver = FactReferenceResolver(
            self.cycle.memory.all_facts, self.cycle.memory.revisions)
        return resolver.resolve(FactReference("ORDINAL", ordinal=ordinal)).to_dict()

    def _resolve_topic_recall(self, text: str) -> dict[str, Any]:
        """Select a previously evidenced topic only through an explicit exact-name command."""
        value = text.strip().rstrip("。！？!?")
        prefixes = ("回到", "继续说", "接着说", "再谈谈", "关于")
        prefix = next((item for item in prefixes if value.startswith(item)), None)
        if prefix is None:
            return {"status": "NOT_APPLICABLE"}
        requested = value[len(prefix):].strip()
        if not requested:
            return {"status": "NEEDS_TOPIC"}
        active = self.cycle.memory.facts
        subjects = sorted({fact.subject for fact in active})
        matches = [subject for subject in subjects if subject == requested]
        if len(matches) != 1:
            return {"status": "NOT_FOUND", "requested_subject": requested}
        subject = matches[0]
        anchors = [fact.source for fact in active if fact.subject == subject]
        # Pick the most recent active source for this exact subject, not a guessed recency target.
        anchor = next((turn["turn_id"] for turn in reversed(self.turns)
                       if turn["speaker"] == "user" and turn["turn_id"] in anchors), None)
        if anchor is None:
            return {"status": "EVIDENCE_ANCHOR_MISSING", "requested_subject": subject}
        evidence = sorted(
            (self._fact_reference(fact)
             for fact in active if fact.subject == subject),
            key=lambda item: (item["subject"], item["relation"], item["object"],
                              item["polarity"], item["source"], item["evidence"]),
        )
        if not evidence:
            return {"status": "EVIDENCE_ANCHOR_MISSING", "requested_subject": subject}
        return {"status": "SELECTED", "subject": subject,
                "anchor_turn_id": anchor, "active_evidence": evidence}

    def _resolve_topic_fact_reference(self, text: str) -> dict[str, Any]:
        """Resolve an explicit one-based ordinal only inside the currently selected topic."""
        match = re.search(
            r"(?:主题内|这个主题内|该主题内)第([0-9]+|[一二三四五六七八九十])(?:条|个)?(?:事实|知识项)",
            text.strip(),
        )
        if match is None:
            return {"status": "NOT_APPLICABLE"}
        token = match.group(1)
        numbers = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
                   "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
        ordinal = int(token) if token.isdigit() else numbers[token]
        if self.context_focus is None or not self._context_focus_has_active_anchor():
            self.context_focus = None
            return {"status": "NEEDS_TOPIC_CONTEXT", "ordinal": ordinal,
                    "subject": None, "candidates": []}
        subject = self.context_focus["subject"]
        active_keys = {fact.key() for fact in self.cycle.memory.facts}
        topic_archive = [fact for fact in self.cycle.memory.all_facts
                         if fact.subject == subject and fact.key() in active_keys]
        resolution = FactReferenceResolver(
            topic_archive, self.cycle.memory.revisions
        ).resolve(FactReference("ORDINAL", ordinal=ordinal)).to_dict()
        return {"status": resolution["status"], "subject": subject,
                "ordinal": ordinal, "requested_ordinal": ordinal,
                "candidates": resolution["candidates"]}

    def _resolve_recent_subject(self, question: str, previous_user_turn):
        """Resolve a leading pronoun only against facts from the immediately previous user turn."""
        raw_question = question.strip()
        question_core = raw_question.rstrip("？?。")
        punctuation = raw_question[len(question_core):]
        match = _ANAPHORIC_QUESTION.fullmatch(question_core)
        if match is None:
            return {"status": "NOT_APPLICABLE", "question": question}
        if previous_user_turn is None:
            return {"status": "NEEDS_CONTEXT", "candidates": []}
        antecedent_id = previous_user_turn["turn_id"]
        subjects = sorted({
            fact.subject for fact in self.cycle.memory.facts
            if fact.source == antecedent_id
        })
        if len(subjects) == 0 and self.context_focus is not None:
            if not self._context_focus_has_active_anchor():
                self.context_focus = None
                return {"status": "NEEDS_CONTEXT", "candidates": [],
                        "antecedent_turn_id": antecedent_id}
            return {"status": "RESOLVED", "subject": self.context_focus["subject"],
                    "question": self.context_focus["subject"] + match.group(2) + punctuation,
                    "antecedent_turn_id": self.context_focus["anchor_turn_id"],
                    "resolution_mode": "CARRIED_FOCUS"}
        if len(subjects) != 1:
            return {
                "status": "NEEDS_CONTEXT",
                "candidates": subjects,
                "antecedent_turn_id": antecedent_id,
            }
        normalized = subjects[0] + match.group(2) + punctuation
        return {
            "status": "RESOLVED",
            "subject": subjects[0],
            "question": normalized,
            "antecedent_turn_id": antecedent_id,
        }

    def _resolve_explicit_correction(self, text: str) -> dict[str, Any]:
        """Resolve a correction only when its parsed subject/relation has one active predecessor."""
        prefix = re.match(
            r"^(?:(?:我)?刚才说错了|(?:我)?前面说错了|前面那个结论不准确|不对|更正|纠正|应该是|准确地说)[，,:：、]?\s*",
            text.strip(),
        )
        if prefix is None:
            return {"status": "NOT_APPLICABLE"}
        parsed = parse_sentence(text.strip()[prefix.end():], source="correction-probe")
        if parsed.fact is None:
            return {"status": "INCOMPLETE"}
        fact = parsed.fact
        candidates = [
            old for old in self.cycle.memory.facts
            if old.subject == fact.subject and old.relation == fact.relation
            and (old.object != fact.object or old.polarity != fact.polarity)
        ]
        if len(candidates) == 1:
            old = candidates[0]
            return {"status": "UNIQUE", "reference_kind": "EXPLICIT_CORRECTION",
                    "subject": fact.subject, "relation": fact.relation,
                    "target_source": old.source, "target_evidence": old.evidence,
                    "normalized_assertion": text.strip()}
        return {"status": "AMBIGUOUS" if candidates else "NOT_FOUND",
                "reference_kind": "EXPLICIT_CORRECTION", "subject": fact.subject,
                "relation": fact.relation, "candidate_sources": sorted({x.source for x in candidates})}

    def _resolve_targeted_location_correction(self, text: str) -> dict[str, Any]:
        """Resolve an explicitly named historical location correction to source evidence."""
        value = text.strip()
        match = _TARGETED_LOCATION_CORRECTION.fullmatch(value)
        reference_kind = "LOCATION"
        if match is None:
            match = _HISTORICAL_SUBJECT_CORRECTION.fullmatch(value)
            reference_kind = "HISTORICAL_STATEMENT" if match is not None else reference_kind
        if match is None:
            return {"status": "NOT_APPLICABLE"}
        subject = match.group("subject")
        candidates = [
            fact for fact in self.cycle.memory.facts
            if fact.subject == subject and fact.relation == "位于"
        ]
        sources = sorted({fact.source for fact in candidates})
        if len(candidates) == 1:
            target = candidates[0]
            normalized = f"不对，{subject}位于{match.group('object')}。"
            return {
                "status": "UNIQUE",
                "reference_kind": reference_kind,
                "subject": subject,
                "relation": "位于",
                "target_source": target.source,
                "target_evidence": target.evidence,
                "normalized_assertion": normalized,
            }
        return {
            "status": "AMBIGUOUS" if candidates else "NOT_FOUND",
            "reference_kind": reference_kind,
            "subject": subject,
            "relation": "位于",
            "candidate_sources": sources,
        }

    def _answer_question(self, question: str) -> tuple[str, dict[str, Any]]:
        result = DerivationQueryEngine(
            self.cycle.memory, self.derivation_graph
        ).answer_question(question)
        status = result.get("status", "UNKNOWN")
        if status == "DERIVED":
            conclusion = {
                "subject": result["subject"], "relation": result["relation"],
                "object": result["object"], "polarity": result["polarity"],
            }
            archived_ids = []
            for proof in result.get("proofs", []):
                if proof.get("kind") != "DERIVED":
                    continue
                parents = [Fact(**item) for item in proof.get("facts", [])]
                record = self.derived_fact_archive.add(
                    conclusion, proof.get("rule"), "1", parents, self.cycle.memory)
                archived_ids.append(record.derivation_id)
            result["derivation_ids"] = archived_ids
            result["derivation_statuses"] = [
                item.status for item in self.derived_fact_archive.reconcile(self.cycle.memory)
                if item.derivation_id in archived_ids
            ]
        organized = organize_answer(result)
        result["answer_organization"] = organized
        return organized["reply"], result

    @staticmethod
    def _acknowledge_observation(result: dict[str, Any], intent_status: str, original_text: str = "") -> str:
        if is_correction_prefix(original_text) and not result["parsed_count"]:
            return "我理解你在修正前面的结论，但还没有明确新的事实内容。请告诉我正确的说法；我会保留旧记录，并在证据唯一时建立修订关系。"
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

    def _select_only_pending_dialogue_repair(self) -> None:
        pending = self.repair_registry.pending()
        if len(pending) != 1:
            self.pending_dialogue_repair = None
            return
        item = pending[0]
        self.pending_dialogue_repair = {
            "cue_turn_id": item["cue_turn_id"],
            "cue_text": item["cue_text"],
            "cue_trace": deepcopy(item["cue_trace"]),
        }

    def _abandon_pending_dialogue_repair(self, rationale: str) -> None:
        if self.pending_dialogue_repair is None:
            return
        cue_turn_id = self.pending_dialogue_repair["cue_turn_id"]
        episode = next((item for item in self.repair_registry.pending()
                        if item["cue_turn_id"] == cue_turn_id), None)
        if episode is not None:
            self.repair_registry.transition(
                episode["episode_id"], "ABANDONED", rationale=rationale)
        remaining = self.repair_registry.pending()
        if len(remaining) == 1:
            item = remaining[0]
            self.pending_dialogue_repair = {
                "cue_turn_id": item["cue_turn_id"],
                "cue_text": item["cue_text"],
                "cue_trace": deepcopy(item["cue_trace"]),
            }
        else:
            self.pending_dialogue_repair = None

    def respond(self, user_text: str) -> dict[str, Any]:
        if not isinstance(user_text,str) or not user_text.strip():
            raise ValueError("user_text must be a non-empty string")
        content = user_text.strip()
        previous_user_turn = None
        if (len(self.turns) >= 2 and self.turns[-1]["speaker"] == "assistant"
                and self.turns[-2]["speaker"] == "user"):
            previous_user_turn = self.turns[-2]
        user_id = self._append_turn("user",content)
        self.record.add_observation(Observation.create(
            observation_id=user_id,content=content,source_id=f"dialogue:{self.session_id}"))
        intent = classify_intent(content)
        dialogue_act_trace = extract_dialogue_act_cues(content)
        task = recognize_task(content)
        parsed_observation_fact = parse_sentence(content, source=user_id).fact
        context_resolution = {"status": "NOT_APPLICABLE"}
        reference_resolution = self._resolve_observation_reference(content, previous_user_turn)
        fact_reference_resolution = self._resolve_fact_reference(content)
        correction_resolution = self._resolve_targeted_location_correction(content)
        if correction_resolution["status"] == "NOT_APPLICABLE":
            correction_resolution = self._resolve_explicit_correction(content)
        if (self.pending_dialogue_repair is not None
                and correction_resolution["status"] not in {"NOT_APPLICABLE", "INCOMPLETE"}):
            self._abandon_pending_dialogue_repair(
                "superseded by a newly explicit correction target")
        dialogue_act_relations = link_dialogue_act_evidence(
            dialogue_act_trace, correction_resolution)
        ordinal_correction = self._ordinal_correction_request(content)
        topic_recall = self._resolve_topic_recall(content)
        topic_fact_reference = self._resolve_topic_fact_reference(content)
        clarification_match = re.fullmatch(r"^(?:我)?(?:指的是|指|说的是|说)\s*(.+?)[。！？!?]?$", content)
        clarification_subject = clarification_match.group(1).strip() if clarification_match else None
        superseded_clarification = None
        if self.pending_clarification is not None and clarification_subject is None:
            superseded_clarification = deepcopy(self.pending_clarification)
            episode = self.clarification_registry.get_open_for_cue(
                superseded_clarification["cue_turn_id"])
            if episode is None:
                raise ValueError("pending clarification has no open lifecycle episode")
            self.clarification_registry.transition(
                episode["episode_id"], "SUPERSEDED", transition_turn_id=user_id,
                reason="new user input was not an explicit clarification of the pending question")
            self.pending_clarification = None
        if (self.pending_correction is None and self.pending_clarification is not None
                and clarification_subject is not None):
            pending = self.pending_clarification
            known_subjects = {fact.subject for fact in self.cycle.memory.facts}
            candidates = pending["candidate_subjects"]
            allowed = candidates if candidates else sorted(known_subjects)
            if clarification_subject not in allowed:
                cognition = {"status": "CLARIFICATION_NOT_MATCHED", "candidate_subjects": list(allowed)}
                if allowed:
                    reply = "这个对象不在当前可确认的上下文候选中。请从候选对象中明确选择：" + "、".join(allowed)
                else:
                    reply = "当前没有可验证的候选对象，请先提供该对象的明确事实。"
                route = "CLARIFICATION"
            else:
                original_question = pending["original_question"].strip()
                question_core = original_question.rstrip("？?。")
                punctuation = original_question[len(question_core):]
                match = _ANAPHORIC_QUESTION.fullmatch(question_core)
                normalized_question = clarification_subject + match.group(2) + punctuation
                reply, cognition = self._answer_question(normalized_question)
                cognition["context_resolution"] = {"status": "RESOLVED", "subject": clarification_subject, "question": normalized_question, "antecedent_turn_id": pending["cue_turn_id"], "resolution_mode": "USER_CLARIFICATION"}
                context_resolution = cognition["context_resolution"]
                cognition.setdefault("answer_organization", {})["context"] = organize_context_resolution(cognition["context_resolution"], pending["original_question"])
                cognition["clarification_turn_id"] = user_id
                # Anchor the resolved topic to the immutable turn that supplied its active
                # subject evidence. The clarification turn identifies the referent,
                # but is not itself a factual assertion about that subject.
                subject_evidence = next(
                    fact for fact in self.cycle.memory.facts
                    if fact.subject == clarification_subject
                )
                self.context_focus = self._make_context_focus(
                    clarification_subject, subject_evidence.source
                )
                episode = self.clarification_registry.get_open_for_cue(pending["cue_turn_id"])
                if episode is None:
                    raise ValueError("pending clarification has no open lifecycle episode")
                self.clarification_registry.transition(
                    episode["episode_id"], "RESOLVED", transition_turn_id=user_id,
                    reason="user explicitly identified a candidate subject")
                self.pending_clarification = None
                route = "CLARIFICATION_RESOLVED"
        elif self.pending_correction is not None:
            ordinal = self.pending_correction["ordinal"]
            archive = self.cycle.memory.all_facts
            target = archive[ordinal - 1] if ordinal <= len(archive) else None
            active = target is not None and target in self.cycle.memory.facts
            replacement_text = content
            prefix = re.match(r"^(?:不对|更正|纠正|应该是|准确地说)[，,:：、]?\s*", replacement_text)
            if prefix:
                replacement_text = replacement_text[prefix.end():]
            parsed_replacement = parse_sentence(replacement_text, source=user_id)
            replacement = parsed_replacement.fact
            if not active:
                cognition = {"status": "CORRECTION_TARGET_UNAVAILABLE", "target_ordinal": ordinal}
                reply = "待修订的档案目标已不存在或已被其他修订取代；我不会改动其他事实。请重新指定有效的事实序号。"
                self.pending_correction = None
                route = "OBSERVATION"
            elif replacement is None:
                cognition = {"status": "NEEDS_REPLACEMENT", "target_ordinal": ordinal}
                reply = "我还没有识别到一条明确的新事实。请用完整陈述说明正确内容；待修订目标仍保留。"
                route = "OBSERVATION"
            elif replacement.subject != target.subject or replacement.relation != target.relation:
                cognition = {"status": "REPLACEMENT_TARGET_MISMATCH", "target_ordinal": ordinal}
                reply = "新说法的对象或关系与指定的旧事实不一致。我不会自动改动；请提供同一对象、同一关系的正确说法。"
                route = "OBSERVATION"
            elif (replacement.object, replacement.polarity) == (target.object, target.polarity):
                cognition = {"status": "NO_CHANGE", "target_ordinal": ordinal}
                reply = "新说法与指定旧事实内容相同，因此不创建修订。"
                route = "OBSERVATION"
            else:
                exact_replacement = Fact(replacement.subject, replacement.relation, replacement.object,
                                         replacement.polarity, content, user_id)
                revision = self.cycle.revise_exact(target, exact_replacement, user_id)
                self.pending_correction = None
                cognition = {"status": "FACT_REVISED", "revision_id": revision.revision_id,
                             "target_ordinal": ordinal, "revision_count": len(self.cycle.memory.revisions)}
                reply = f"已按档案第 {ordinal} 条事实建立精确修订；旧证据保留，新事实已生效。"
                route = "OBSERVATION"
        elif re.fullmatch(r"(?:选择|选中)(?:待处理)?第([0-9]+|[一二三四五六七八九十])(?:个|次)?(?:待处理)?(?:纠错|修复)事件[。！？!?]?", content.strip()):
            match = re.fullmatch(r"(?:选择|选中)(?:待处理)?第([0-9]+|[一二三四五六七八九十])(?:个|次)?(?:待处理)?(?:纠错|修复)事件[。！？!?]?", content.strip())
            token = match.group(1)
            number_map = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
                          "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
            ordinal = int(token) if token.isdigit() else number_map[token]
            pending = self.repair_registry.pending()
            if ordinal < 1 or ordinal > len(pending):
                cognition = {"status": "REPAIR_EPISODE_NOT_FOUND",
                             "requested_ordinal": ordinal, "pending_count": len(pending)}
                reply = f"当前只有 {len(pending)} 个未完成的纠错事件，没有第 {ordinal} 个。"
            else:
                selected = pending[ordinal - 1]
                self.pending_dialogue_repair = {
                    "cue_turn_id": selected["cue_turn_id"],
                    "cue_text": selected["cue_text"],
                    "cue_trace": deepcopy(selected["cue_trace"]),
                }
                cognition = {"status": "REPAIR_EPISODE_SELECTED",
                             "episode_id": selected["episode_id"],
                             "cue_turn_id": selected["cue_turn_id"],
                             "selection_ordinal": ordinal}
                reply = f"已选择第 {ordinal} 个纠错事件（提示原文：“{selected['cue_text']}”）。请提供这次纠错的正确说法。"
            route = "REPAIR_EPISODE_SELECTION"
        elif (len(self.repair_registry.pending()) > 1
              and self.pending_dialogue_repair is None
              and correction_resolution["status"] == "NOT_APPLICABLE"
              and ordinal_correction is None
              and topic_recall["status"] == "NOT_APPLICABLE"
              and topic_fact_reference["status"] == "NOT_APPLICABLE"
              and task is None and intent.status != "QUESTION"
              and parsed_observation_fact is not None
              and any(old.subject == parsed_observation_fact.subject
                      and old.relation == parsed_observation_fact.relation
                      for old in self.cycle.memory.facts)):
            cognition = {"status": "NEEDS_REPAIR_EPISODE_SELECTION",
                         "pending_episode_ids": [item["episode_id"] for item in self.repair_registry.pending()],
                         "pending_cue_turn_ids": [item["cue_turn_id"] for item in self.repair_registry.pending()]}
            reply = "当前有多个未完成的纠错事件，这条新说法可能对应其中多个事件。我已保留原始输入，但不会猜测关联对象。请明确指出要继续哪一次纠错。"
            route = "OBSERVATION"
        elif (self.pending_dialogue_repair is not None
              and any(item["cue_turn_id"] == self.pending_dialogue_repair["cue_turn_id"]
                      for item in self.repair_registry.pending())
              and correction_resolution["status"] == "NOT_APPLICABLE"
              and ordinal_correction is None
              and topic_recall["status"] == "NOT_APPLICABLE"
              and topic_fact_reference["status"] == "NOT_APPLICABLE"
              and task is None and intent.status != "QUESTION"
              and parse_sentence(content, source=user_id).fact is not None):
            parsed_replacement = parse_sentence(content, source=user_id).fact
            if parsed_replacement is None:
                cognition = {"status": "PENDING_DIALOGUE_REPAIR_NEEDS_REPLACEMENT"}
                reply = "上一轮的纠错请求仍待补充。请给出完整的新说法；原事实暂不修改。"
                route = "OBSERVATION"
            else:
                same_slot = [
                    old for old in self.cycle.memory.facts
                    if old.subject == parsed_replacement.subject
                    and old.relation == parsed_replacement.relation
                ]
                candidates = [
                    old for old in same_slot
                    if (old.object, old.polarity) !=
                       (parsed_replacement.object, parsed_replacement.polarity)
                ]
                if len(candidates) == 1:
                    old = candidates[0]
                    exact_replacement = Fact(
                        parsed_replacement.subject, parsed_replacement.relation,
                        parsed_replacement.object, parsed_replacement.polarity,
                        content, user_id)
                    revision = self.cycle.revise_exact(old, exact_replacement, user_id)
                    correction_resolution = {
                        "status": "UNIQUE", "reference_kind": "PENDING_DIALOGUE_REPAIR",
                        "subject": old.subject, "relation": old.relation,
                        "target_source": old.source, "target_evidence": old.evidence,
                        "normalized_assertion": content, "replacement_source": user_id,
                        "replacement_evidence": content,
                        "cue_source": self.pending_dialogue_repair["cue_turn_id"],
                    }
                    dialogue_act_relations = link_dialogue_act_evidence(
                        self.pending_dialogue_repair["cue_trace"], correction_resolution)
                    for relation in dialogue_act_relations["relations"]:
                        relation["cue_source_id"] = self.pending_dialogue_repair["cue_turn_id"]
                    dialogue_act_relations = bind_replacement_evidence(
                        dialogue_act_relations, user_id, content)
                    active_episode = next(
                        item for item in self.repair_registry.pending()
                        if item["cue_turn_id"] == self.pending_dialogue_repair["cue_turn_id"])
                    self.repair_registry.transition(
                        active_episode["episode_id"], "COMPLETED",
                        candidate_target_refs=[self._fact_reference(old)],
                        replacement_turn_id=user_id, replacement_evidence=content)
                    self._select_only_pending_dialogue_repair()
                    cognition = {"status": "FACT_REVISED", "revision_id": revision.revision_id,
                                 "revision_count": len(self.cycle.memory.revisions)}
                    reply = "已将上一轮的纠错请求与这条新说法关联；唯一匹配的旧事实已修订，原始证据和跨轮修复链均已保留。"
                elif len(candidates) > 1:
                    active_episode = next(
                        item for item in self.repair_registry.pending()
                        if item["cue_turn_id"] == self.pending_dialogue_repair["cue_turn_id"])
                    self.repair_registry.transition(
                        active_episode["episode_id"], "AMBIGUOUS",
                        candidate_target_refs=[self._fact_reference(item) for item in candidates],
                        rationale="multiple active facts match the exact subject/relation slot")
                    cognition = {"status": "PENDING_DIALOGUE_REPAIR_AMBIGUOUS",
                                 "candidate_sources": sorted({item.source for item in candidates})}
                    reply = "这条新说法对应多条可能的旧事实，无法确定修订目标。请明确指出要更正的旧记录；我暂不修改知识。"
                elif same_slot:
                    active_episode = next(
                        item for item in self.repair_registry.pending()
                        if item["cue_turn_id"] == self.pending_dialogue_repair["cue_turn_id"])
                    self.repair_registry.transition(
                        active_episode["episode_id"], "NO_CHANGE",
                        candidate_target_refs=[self._fact_reference(item) for item in same_slot],
                        rationale="replacement proposition is unchanged")
                    cognition = {"status": "PENDING_DIALOGUE_REPAIR_NO_CHANGE"}
                    reply = "新说法与已有事实相同，没有可执行的修订；待处理的纠错请求仍保留。"
                else:
                    cognition = self.cycle.observe(content, source=user_id)
                    reply = self._acknowledge_observation(cognition, intent.status, content)
                route = "OBSERVATION"
        elif ordinal_correction is not None:
            # A newly explicit archive target supersedes the older unanchored repair request.
            self._abandon_pending_dialogue_repair(
                "superseded by an explicit archive ordinal target")
            archive = self.cycle.memory.all_facts
            if ordinal_correction < 1 or ordinal_correction > len(archive):
                cognition = {"status": "FACT_REFERENCE_NOT_FOUND", "target_ordinal": ordinal_correction}
                reply = f"档案中没有第 {ordinal_correction} 条事实；不会猜测其他目标。"
            elif archive[ordinal_correction - 1] not in self.cycle.memory.facts:
                cognition = {"status": "CORRECTION_TARGET_SUPERSEDED", "target_ordinal": ordinal_correction}
                reply = f"第 {ordinal_correction} 条事实已经被修订，不能再次作为当前目标。"
            else:
                self.pending_correction = {"ordinal": ordinal_correction}
                cognition = {"status": "CORRECTION_TARGET_PENDING", "target_ordinal": ordinal_correction}
                reply = f"已定位档案第 {ordinal_correction} 条事实：{archive[ordinal_correction - 1].subject}—{archive[ordinal_correction - 1].relation}—{archive[ordinal_correction - 1].object}。请提供这条事实的正确说法。"
            route = "OBSERVATION"
        elif correction_resolution["status"] == "UNIQUE":
            cognition = self.cycle.observe(
                correction_resolution["normalized_assertion"],
                source=user_id,
                evidence_override=content,
            )
            reply = "我已将这条明确指向“" + correction_resolution["subject"] + "”的位置纠错与唯一匹配的旧记录关联；原始说法和修订链均已保留。"
            route = "OBSERVATION"
        elif correction_resolution["status"] in {"AMBIGUOUS", "NOT_FOUND"}:
            cognition = {"status": "NEEDS_CLARIFICATION", "parsed_count": 0, "new_fact_count": 0,
                         "revision_count": 0, "correction_resolution": correction_resolution}
            if correction_resolution["status"] == "AMBIGUOUS":
                reply = "我找到了该对象的多条位置记录，无法确定你要修正哪一条；请明确指出要更正的旧结论。"
            else:
                reply = "我没有找到该对象已有的明确旧记录，因此暂不创建修订；请先说明原来的结论。"
            route = "OBSERVATION"
        elif correction_resolution["status"] == "INCOMPLETE":
            if "CORRECTION" in dialogue_act_trace.get("labels", []):
                self.repair_registry.open(user_id, content, dialogue_act_trace)
                self._select_only_pending_dialogue_repair()
            cognition = {"status": "NEEDS_REPLACEMENT", "parsed_count": 0, "new_fact_count": 0,
                         "revision_count": 0, "correction_resolution": correction_resolution}
            reply = "我识别到你要修正前面的结论，但没有解析出新的明确事实。请告诉我正确的说法；旧记录保持不变。"
            route = "OBSERVATION"
        elif (self.context_focus is not None
              and (object_match := re.fullmatch(r"选择(?:主题内)?对象[“\"「]?([^”\"」。！？!?]+)[”\"」]?[。！？!?]?", content.strip()))):
            object_name = object_match.group(1).strip()
            object_facts = [fact for fact in self.cycle.memory.facts
                            if fact.subject == self.context_focus["subject"]
                            and fact.object == object_name]
            if not self._context_focus_has_active_anchor() or not object_facts:
                cognition = {"status": "TOPIC_OBJECT_NOT_FOUND",
                             "topic_subject": self.context_focus["subject"],
                             "requested_object": object_name}
                reply = f"当前主题“{self.context_focus['subject']}”没有对象“{object_name}”的有效事实；不会猜测相近对象。"
            else:
                refs = [self._fact_reference(fact) for fact in object_facts]
                refs.sort(key=lambda item: (item["relation"], item["object"], item["source"]))
                self.context_focus["object_focus"] = {"object": object_name, "fact_refs": refs}
                self.context_focus.pop("selected_fact_ref", None)
                cognition = {"status": "TOPIC_OBJECT_SELECTED",
                             "topic_subject": self.context_focus["subject"],
                             "object": object_name, "fact_count": len(refs)}
                reply = f"已在“{self.context_focus['subject']}”主题中选中对象“{object_name}”，关联 {len(refs)} 条有效事实。"
            route = "TOPIC_OBJECT_SELECTION"
        elif (self.context_focus is not None
              and re.search(r"^(?:这个|该|选中的)对象(?:有哪些|有什么)事实", content.strip())):
            object_focus = self.context_focus.get("object_focus")
            if not self._context_focus_has_active_anchor() or object_focus is None:
                cognition = {"status": "NEEDS_TOPIC_OBJECT"}
                reply = "当前没有已验证的主题对象选择。请先在当前主题中明确选择一个对象。"
            else:
                refs = object_focus["fact_refs"]
                cognition = {"status": "DIRECT_TOPIC_OBJECT_FACTS",
                             "topic_subject": self.context_focus["subject"],
                             "object": object_focus["object"], "facts": refs}
                reply = "该对象在当前主题中的有效事实：" + "；".join(
                    f"{item['subject']}—{item['relation']}—{item['object']}" for item in refs)
            route = "TOPIC_OBJECT_FACTS_LOOKUP"
        elif (topic_fact_reference["status"] == "UNIQUE"
              and re.search(r"^(?:选择|选中)(?:主题内)?第", content.strip())):
            candidate = topic_fact_reference["candidates"][0]
            self.context_focus = self._make_context_focus(
                topic_fact_reference["subject"], self.context_focus["anchor_turn_id"])
            self.context_focus["selected_fact_ref"] = {
                "subject": candidate["subject"], "relation": candidate["relation"],
                "object": candidate["object"], "polarity": candidate["polarity"],
                "source": candidate["source_id"], "evidence": candidate["evidence"]}
            cognition = {"status": "TOPIC_FACT_SELECTED",
                         "topic_subject": topic_fact_reference["subject"],
                         "topic_ordinal": topic_fact_reference["ordinal"],
                         "selected_fact_ref": dict(self.context_focus["selected_fact_ref"])}
            reply = (f"已选中“{topic_fact_reference['subject']}”主题内第 "
                     f"{topic_fact_reference['ordinal']} 条事实；后续可用“这条事实”继续查询。")
            route = "TOPIC_FACT_SELECTION"
        elif (self.context_focus is not None
              and re.search(r"^(?:这条|该条|选中的)事实(?:的)?(?:是什么|内容|证据|原文|状态)", content.strip())):
            selected = self.context_focus.get("selected_fact_ref")
            matching = [fact for fact in self.cycle.memory.facts
                        if selected is not None and self._fact_reference(fact) == selected]
            if not self._context_focus_has_active_anchor() or len(matching) != 1:
                self.context_focus = None
                cognition = {"status": "SELECTED_TOPIC_FACT_UNAVAILABLE"}
                reply = "当前选中的主题事实已失效或无法唯一验证；请重新选择主题内的有效事实。"
            else:
                fact = matching[0]
                cognition = {"status": "DIRECT_SELECTED_TOPIC_FACT",
                             **self._fact_reference(fact)}
                reply = (f"选中的事实是：{fact.subject}—{fact.relation}—{fact.object}。"
                         f"原始证据：“{fact.evidence}”；来源：{fact.source}。")
            route = "TOPIC_SELECTED_FACT_LOOKUP"
        elif (topic_fact_reference["status"] != "NOT_APPLICABLE"
              and re.search(r"(?:是什么|内容|证据|原文|状态|哪条)", content)):
            if topic_fact_reference["status"] == "UNIQUE":
                candidate = topic_fact_reference["candidates"][0]
                cognition = {**candidate, "status": "DIRECT_TOPIC_FACT_REFERENCE",
                             "topic_subject": topic_fact_reference["subject"],
                             "topic_ordinal": topic_fact_reference["ordinal"]}
                reply = (f"“{topic_fact_reference['subject']}”主题内第 "
                         f"{topic_fact_reference['ordinal']} 条有效事实是："
                         f"{candidate['subject']}—{candidate['relation']}—{candidate['object']}。"
                         f"原始证据：“{candidate['evidence']}”；来源：{candidate['source_id']}。")
            elif topic_fact_reference["status"] == "NEEDS_TOPIC_CONTEXT":
                cognition = {"status": "NEEDS_TOPIC_CONTEXT",
                             "requested_ordinal": topic_fact_reference["ordinal"]}
                reply = "当前没有已选定且有效的主题上下文。请先明确回到一个已记录的主题，再查询主题内事实。"
            else:
                cognition = {"status": "TOPIC_FACT_REFERENCE_NOT_FOUND",
                             "topic_subject": topic_fact_reference["subject"],
                             "requested_ordinal": topic_fact_reference["ordinal"],
                             "available_fact_count": len([
                                 fact for fact in self.cycle.memory.facts
                                 if fact.subject == topic_fact_reference["subject"]])}
                reply = (f"“{topic_fact_reference['subject']}”主题当前只有 "
                         f"{cognition['available_fact_count']} 条有效事实，没有第 "
                         f"{topic_fact_reference['requested_ordinal']} 条。")
            route = "TOPIC_FACT_REFERENCE_LOOKUP"
        elif (fact_reference_resolution["status"] == "UNIQUE"
              and re.search(r"(?:是什么|内容|证据|原文|状态|哪条)", content)):
            candidate = fact_reference_resolution["candidates"][0]
            cognition = {**candidate, "fact_status": candidate["status"], "status": "DIRECT_FACT_REFERENCE"}
            relation_labels = {
                "IS_A": "属于", "REQUIRES": "需要", "出生于": "出生于",
                "发明": "发明", "位于": "位于", "包含": "包含",
                "首都是": "首都是", "是": "是",
            }
            relation_label = relation_labels.get(candidate["relation"], candidate["relation"])
            proposition = f"{candidate['subject']}—{relation_label}—{candidate['object']}"
            state_text = "已被明确修订" if candidate["status"] == "SUPERSEDED" else "当前有效"
            reply = (f"档案第 {candidate['sequence']} 条事实是：{proposition}。"
                     f"原始证据：“{candidate['evidence']}”；来源：{candidate['source_id']}；"
                     f"状态：{state_text}。关联修订：{len(candidate['revision_ids'])} 条。")
            route = "FACT_REFERENCE_LOOKUP"
        elif (fact_reference_resolution["status"] == "NOT_FOUND"
              and fact_reference_resolution.get("reference", {}).get("kind") == "ORDINAL"
              and re.search(r"(?:是什么|内容|证据|原文|状态|哪条)", content)):
            cognition = {"status": "FACT_REFERENCE_NOT_FOUND",
                         "available_fact_count": len(self.cycle.memory.all_facts)}
            reply = (f"没有第 {fact_reference_resolution['reference']['ordinal']} 条事实；"
                     f"当前档案共有 {len(self.cycle.memory.all_facts)} 条事实。")
            route = "FACT_REFERENCE_LOOKUP"
        elif (reference_resolution["status"] == "UNIQUE"
              and re.search(r"(?:是什么|内容|说了什么|记录了什么|原文)", content)):
            candidate = reference_resolution["candidates"][0]
            cognition = {
                "status": "DIRECT_REFERENCE",
                "observation_id": candidate["observation_id"],
                "observation_sequence": candidate["sequence"],
                "source_id": candidate["source_id"],
                "fact_count": candidate["fact_count"],
                "event_sequences": candidate["event_sequences"],
            }
            reply = ("找到对应的历史观察，原文是：“" + candidate["content"] +
                     "”。该观察关联 " + str(candidate["fact_count"]) +
                     " 条已解析事实；这是对原始记录的复述，不代表对内容真实性的独立验证。")
            route = "REFERENCE_LOOKUP"
        elif (reference_resolution["status"] == "NOT_FOUND"
              and reference_resolution.get("reference", {}).get("kind") in {"ORDINAL", "ANCHORED"}
              and re.search(r"(?:是什么|内容|说了什么|记录了什么|原文)", content)):
            cognition = {"status": "REFERENCE_NOT_FOUND",
                         "available_observation_count": len(self.record.observations) - 1}
            reply = ("没有找到对应的历史观察。当前可供检索的历史观察共 " +
                     str(len(self.record.observations) - 1) + " 条；我不会用其他记录代替。")
            route = "REFERENCE_LOOKUP"
        elif topic_recall["status"] != "NOT_APPLICABLE":
            if topic_recall["status"] == "SELECTED":
                cognition = {"status": "TOPIC_SELECTED", "subject": topic_recall["subject"],
                             "anchor_turn_id": topic_recall["anchor_turn_id"]}
                reply = f"已回到“{topic_recall['subject']}”这个主题；后续追问将优先依据该主题仍有效的记录。"
            else:
                cognition = {**topic_recall, "status": "TOPIC_NOT_AVAILABLE"}
                reply = "我没有找到这个主题对应的唯一有效记录；请先补充相关内容，或明确主题名称。"
            route = "TOPIC_RECALL"
        elif task is not None:
            cognition = execute_task(task, self.cycle, self.record)
            reply = cognition["reply"]
            route = "TASK"
        elif intent.status == "QUESTION":
            context_resolution = self._resolve_recent_subject(content, previous_user_turn)
            if context_resolution["status"] == "NEEDS_CONTEXT":
                context_trace = organize_context_resolution(context_resolution, content)
                cognition = {
                    "status": "NEEDS_CONTEXT",
                    "subject": None,
                    "relation": None,
                    "object": None,
                    "polarity": None,
                    "proofs": [],
                    "context_resolution": context_resolution,
                    "answer_organization": context_trace,
                }
                reply = "你说的对象目前无法从上下文证据中唯一确定。请明确指出你指的是哪个对象。"
                self.pending_clarification = {"original_question": content, "cue_turn_id": user_id, "candidate_subjects": list(context_resolution.get("candidates", []))}
                self.clarification_registry.open(
                    user_id, content, self.pending_clarification["candidate_subjects"])
            else:
                query = context_resolution.get("question", content)
                reply,cognition = self._answer_question(query)
                if context_resolution["status"] == "RESOLVED":
                    cognition["context_resolution"] = context_resolution
                    cognition.setdefault("answer_organization", {})["context"] = (
                        organize_context_resolution(context_resolution, content)
                    )
            route = "QUESTION"
        else:
            cognition = self.cycle.observe(content,source=user_id)
            reply = self._acknowledge_observation(cognition,intent.status,content)
            route = "OBSERVATION"
        if route == "TOPIC_RECALL" and topic_recall["status"] == "SELECTED":
            if self.context_focus is not None and self._context_focus_has_active_anchor():
                self.topic_contexts[self.context_focus["subject"]] = deepcopy(self.context_focus)
            recalled = self.topic_contexts.get(topic_recall["subject"])
            if recalled is not None:
                self.context_focus = deepcopy(recalled)
            else:
                self.context_focus = self._make_context_focus(
                    topic_recall["subject"], topic_recall["anchor_turn_id"])
        elif context_resolution.get("status") == "RESOLVED":
            if route == "CLARIFICATION_RESOLVED":
                # User clarification identifies the referent but is not itself
                # factual evidence. Preserve the evidence-anchored focus created
                # in the clarification branch above.
                if (self.context_focus is None
                        or self.context_focus.get("subject") != context_resolution["subject"]
                        or not self._context_focus_has_active_anchor()):
                    raise ValueError(
                        "resolved clarification focus must remain anchored to active subject evidence"
                    )
            else:
                self.context_focus = self._make_context_focus(
                    context_resolution["subject"], context_resolution["antecedent_turn_id"])
        elif (route in {"TOPIC_FACT_REFERENCE_LOOKUP", "TOPIC_FACT_SELECTION", "TOPIC_SELECTED_FACT_LOOKUP", "TOPIC_OBJECT_SELECTION", "TOPIC_OBJECT_FACTS_LOOKUP"}
              and self.context_focus is not None and self._context_focus_has_active_anchor()):
            pass
        else:
            current_subjects = sorted({fact.subject for fact in self.cycle.memory.facts if fact.source == user_id})
            self.context_focus = (self._make_context_focus(current_subjects[0], user_id)
                                  if len(current_subjects) == 1 else None)
        # Retain the active topic focus as a separately validated registry entry.
        if self.context_focus is not None and self._context_focus_has_active_anchor():
            self.topic_contexts[self.context_focus["subject"]] = deepcopy(self.context_focus)
        # Corrections may supersede evidence held by older topics; discard only stale entries.
        for subject, focus in list(self.topic_contexts.items()):
            current = self.context_focus
            self.context_focus = focus
            valid = self._context_focus_has_active_anchor()
            self.context_focus = current
            if not valid:
                del self.topic_contexts[subject]
        if (correction_resolution.get("status") == "UNIQUE"
                and cognition.get("revision_count", 0) > 0):
            dialogue_act_relations = bind_replacement_evidence(
                dialogue_act_relations, user_id, content)
            correction_resolution["replacement_source"] = user_id
            correction_resolution["replacement_evidence"] = content
        if superseded_clarification is not None:
            cognition["clarification_lifecycle"] = {
                "status": "SUPERSEDED",
                "cue_turn_id": superseded_clarification["cue_turn_id"],
                "original_question": superseded_clarification["original_question"],
                "superseding_turn_id": user_id,
                "reason": "new user input was not an explicit clarification of the pending question",
            }
        assistant_id = self._append_turn("assistant",reply,reply_to=user_id)
        return {"session_id":self.session_id,"user_turn_id":user_id,"assistant_turn_id":assistant_id,
                "route":route,"intent_status":intent.status,"dialogue_act_trace":dialogue_act_trace,
                "dialogue_act_relations":dialogue_act_relations,
                "reply":reply,"cognition":cognition,
                "context_resolution":context_resolution,
                "correction_resolution":correction_resolution,
                "reference_resolution":reference_resolution,
                "fact_reference_resolution":fact_reference_resolution,
                "topic_resolution":topic_recall,
                "topic_fact_reference":topic_fact_reference,
                "derivation_graph_statuses": self.derivation_graph.reconcile(self.cycle.memory),
                "derived_fact_archive_statuses":[
                    {"derivation_id":item.derivation_id,
                     "status":item.status,
                     "rule_id":item.rule_id,
                     "rule_version":item.rule_version,
                     "conclusion":deepcopy(item.conclusion),
                     "parent_fact_refs":[deepcopy(ref) for ref in item.parent_fact_refs],
                     "created_sequence":item.created_sequence}
                    for item in self.derived_fact_archive.reconcile(self.cycle.memory)
                ],
                "turn_count":len(self.turns),"observation_count":len(self.record.observations),
                "knowledge_count":len(self.cycle.memory.facts)}

    def snapshot(self) -> dict[str, Any]:
        return {"schema_version":SCHEMA_VERSION,"session_id":self.session_id,
                "turns":deepcopy(self.turns),"cognitive_record":self.record.snapshot(),
                "cognitive_cycle":self.cycle.snapshot(),
                "pending_correction":deepcopy(self.pending_correction) if self.pending_correction is not None else None,
                "pending_clarification":deepcopy(self.pending_clarification) if self.pending_clarification is not None else None,
                "pending_dialogue_repair":deepcopy(self.pending_dialogue_repair) if self.pending_dialogue_repair is not None else None,
                "repair_registry":self.repair_registry.snapshot(),
                "clarification_registry":self.clarification_registry.snapshot(),
                "derived_fact_archive":self.derived_fact_archive.snapshot(),
                "derivation_graph":self.derivation_graph.snapshot(),
                "context_focus":deepcopy(self.context_focus) if self.context_focus is not None else None,
                "topic_contexts":deepcopy(self.topic_contexts)}

    @classmethod
    def restore(cls,payload: dict[str, Any]) -> "DialogueSession":
        if not isinstance(payload,dict) or payload.get("schema_version") != SCHEMA_VERSION:
            raise ValueError("unsupported dialogue-session snapshot schema")
        if not isinstance(payload.get("turns"),list):
            raise ValueError("dialogue-session turns must be a list")
        # Validate graph invariants first so duplicate IDs and malformed turn order
        # retain their specific diagnostics before namespace/focus validation.
        cls._validate_turns(payload["turns"])
        # Then validate the session-scoped namespace before context-focus checks.
        session_id = payload.get("session_id")
        if isinstance(session_id, str) and session_id.strip():
            for turn in payload["turns"]:
                if isinstance(turn, dict) and isinstance(turn.get("sequence"), int):
                    expected_id = f"{session_id}:turn:{turn['sequence']}"
                    if turn.get("turn_id") != expected_id:
                        raise ValueError("dialogue turn id does not match its session and sequence")
        record = CognitiveRecord.restore(payload["cognitive_record"])
        cycle = CognitiveCycle.restore(payload["cognitive_cycle"])
        session = cls(session_id,cycle,record,payload["turns"],payload.get("pending_correction"),payload.get("context_focus"),payload.get("topic_contexts"),payload.get("pending_dialogue_repair"),payload.get("repair_registry"),payload.get("derived_fact_archive"),payload.get("derivation_graph"),payload.get("pending_clarification"),payload.get("clarification_registry"))
        users = [t for t in session.turns if t["speaker"] == "user"]
        if len(users) != len(record.observations):
            raise ValueError("user turns and raw observations do not match")
        if [t["turn_id"] for t in users] != [o.observation_id for o in record.observations]:
            raise ValueError("raw observations are not aligned with user turns")
        for turn, observation in zip(users, record.observations):
            if turn["content"] != observation.content:
                raise ValueError("user turn content does not match its immutable raw observation")
            expected_id = f"{session.session_id}:turn:{turn['sequence']}"
            if turn["turn_id"] != expected_id:
                raise ValueError("dialogue turn id does not match its session and sequence")
        cls._validate_fact_source_evidence(session)
        cls._validate_completed_repair_revision_links(session)
        cls._validate_clarification_episode_turn_links(session)
        return session

    @staticmethod
    def _validate_clarification_episode_turn_links(session: "DialogueSession") -> None:
        """Bind clarification lifecycle anchors to immutable user turns."""
        user_turns = {
            turn["turn_id"]: turn for turn in session.turns
            if turn["speaker"] == "user"
        }
        for episode in session.clarification_registry.episodes:
            cue = user_turns.get(episode["cue_turn_id"])
            if cue is None or cue["content"] != episode["original_question"]:
                raise ValueError(
                    "clarification cue must match its immutable original question turn")
            transition_id = episode["transition_turn_id"]
            if transition_id is not None:
                transition = user_turns.get(transition_id)
                if (transition is None
                        or transition["sequence"] <= cue["sequence"]):
                    raise ValueError(
                        "clarification transition must reference a later immutable user turn")

    @staticmethod
    def _validate_fact_source_evidence(session: "DialogueSession") -> None:
        """Bind session-local facts to exact evidence spans in immutable user turns.

        External/imported fact sources remain explicitly outside this dialogue-local
        check; a source claiming this session's turn namespace must resolve exactly.
        """
        user_turns = {
            turn["turn_id"]: turn for turn in session.turns
            if turn["speaker"] == "user"
        }
        prefix = f"{session.session_id}:turn:"
        for fact in session.cycle.memory.all_facts:
            if not fact.source.startswith(prefix):
                continue
            turn = user_turns.get(fact.source)
            if turn is None:
                raise ValueError(
                    "session-local fact source must reference an immutable user turn")
            if not fact.evidence or fact.evidence not in turn["content"]:
                raise ValueError(
                    "fact evidence must be an exact span of its immutable source turn")

    @staticmethod
    def _validate_completed_repair_revision_links(session: "DialogueSession") -> None:
        """Bind completed repair episodes to the exact archived fact revision."""
        revisions = session.cycle.memory.revisions
        user_turns = {
            turn["turn_id"]: turn for turn in session.turns
            if turn["speaker"] == "user"
        }
        used_revision_ids: set[str] = set()
        for episode in session.repair_registry.episodes:
            if episode["status"] != "COMPLETED":
                continue
            cue = user_turns.get(episode["cue_turn_id"])
            replacement_turn = user_turns.get(episode["replacement_turn_id"])
            if (cue is None or replacement_turn is None
                    or cue["sequence"] >= replacement_turn["sequence"]
                    or replacement_turn["content"] != episode["replacement_evidence"]):
                raise ValueError(
                    "completed repair episode must bind to an ordered immutable user-turn pair")
            target = episode["candidate_target_refs"][0]
            matches = [
                revision for revision in revisions
                if revision.previous_source == target.get("source")
                and revision.subject == target.get("subject")
                and revision.relation == target.get("relation")
                and revision.previous_object == target.get("object")
                and revision.previous_polarity == target.get("polarity")
                and (not revision.previous_evidence
                     or revision.previous_evidence == target.get("evidence"))
                and revision.replacement_source == episode["replacement_turn_id"]
                and (not revision.replacement_evidence
                     or revision.replacement_evidence == episode["replacement_evidence"])
            ]
            if len(matches) != 1 or matches[0].revision_id in used_revision_ids:
                raise ValueError(
                    "completed repair episodes must bind one-to-one to archived fact revisions")
            used_revision_ids.add(matches[0].revision_id)

    def save(self,path: str | Path) -> None:
        target=Path(path); target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(json.dumps(self.snapshot(),ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")

    @classmethod
    def load(cls,path: str | Path) -> "DialogueSession":
        return cls.restore(json.loads(Path(path).read_text(encoding="utf-8")))
