"""Deterministic response policy over bounded query evidence; not a language parser."""
from __future__ import annotations
from copy import deepcopy


def organize_answer(result: dict) -> dict:
    if not isinstance(result, dict):
        raise TypeError("query result must be a dictionary")
    status = result.get("status")
    query = {key: result.get(key) for key in ("subject", "relation", "object")}
    if status not in {"DIRECT", "DERIVED", "CONFLICT", "UNKNOWN"}:
        raise ValueError("unsupported query status")
    if status == "UNKNOWN" and not all(isinstance(v, str) and v.strip() for v in query.values()):
        return {"decision": "UNSUPPORTED",
                "reply": "我还不能可靠解析这个问题的对象或关系；请换一种明确的问法，我不会猜测答案。",
                "query": query, "provenance": [],
                "reason": result.get("reason", "unsupported question form")}
    proofs = result.get("proofs", [])
    if not isinstance(proofs, list):
        raise ValueError("query proofs must be a list")
    provenance = []
    for proof in proofs:
        if not isinstance(proof, dict) or proof.get("kind") not in {"DIRECT", "DERIVED"}:
            raise ValueError("invalid query proof")
        facts = proof.get("facts", [])
        if not isinstance(facts, list):
            raise ValueError("proof facts must be a list")
        for item in facts:
            if (not isinstance(item, dict)
                    or any(not isinstance(item.get(k), str) or not item[k]
                           for k in ("subject", "relation", "object", "evidence", "source"))
                    or not isinstance(item.get("polarity"), bool)):
                raise ValueError("proof contains invalid fact evidence")
        provenance.append({"kind": proof["kind"], "rule": proof.get("rule"),
                           "facts": deepcopy(facts)})
    if status in {"DIRECT", "DERIVED"}:
        expected = "DIRECT" if status == "DIRECT" else "DERIVED"
        if not provenance or any(p["kind"] != expected for p in provenance):
            raise ValueError(f"{status} result requires matching proof evidence")
        if status == "DIRECT":
            for proof in provenance:
                if not any(
                    (fact["subject"], fact["relation"], fact["object"])
                    == (query["subject"], query["relation"], query["object"])
                    for fact in proof["facts"]
                ):
                    raise ValueError("DIRECT proof does not support the requested proposition")
        polarity = result.get("polarity")
        if not isinstance(polarity, bool):
            raise ValueError(f"{status} result requires boolean polarity")
        if status == "DERIVED":
            admission = result.get("query_evidence", {})
            derivations = admission.get("derivations", []) if isinstance(admission, dict) else []
            if (not isinstance(admission, dict) or admission.get("path") != "DERIVED"
                    or admission.get("graph_admission") != "ADMITTED" or not derivations):
                return {"decision": "NOT_ADMITTED",
                        "reply": "推导结论尚未通过推导图准入；我不会将其作为答案。",
                        "query": query, "provenance": provenance}
        proposition = f"{query['subject']}—{query['relation']}—{query['object']}"
        answer = "是" if polarity else "不是"
        prefix = "根据当前直接记录" if status == "DIRECT" else "根据当前记录和已准入的推导链"
        output = {"decision": "ANSWER",
                  "reply": f"{prefix}，{proposition}：{answer}。",
                  "query": query, "polarity": polarity, "provenance": provenance}
        if status == "DERIVED":
            output["admitted_derivations"] = deepcopy(derivations)
        return output
    if status == "CONFLICT":
        polarities = {
            fact["polarity"]
            for proof in provenance
            for fact in proof["facts"]
            if (fact["subject"], fact["relation"], fact["object"])
            == (query["subject"], query["relation"], query["object"])
        }
        if len(provenance) < 2 or polarities != {True, False}:
            raise ValueError("CONFLICT requires evidence for both polarities of the requested proposition")
        return {"decision": "EXPLAIN_CONFLICT",
                "reply": "现有记录中存在相互冲突的证据，我暂时不能给出确定答案。请确认哪条记录准确。",
                "query": query, "provenance": provenance}
    if provenance:
        raise ValueError("UNKNOWN result must not contain proof evidence")
    return {"decision": "NEEDS_CLARIFICATION",
            "reply": f"目前没有足够证据判断“{query['subject']}—{query['relation']}—{query['object']}”；当前结论为未知。你能补充一条明确记录吗？",
            "query": query, "provenance": []}


def organize_context_resolution(resolution: dict, original_question: str) -> dict:
    """Preserve anaphora resolution as an explicit trace, or request clarification."""
    if not isinstance(resolution, dict) or not isinstance(original_question, str):
        raise TypeError("context resolution and original question are required")
    status = resolution.get("status")
    if status == "RESOLVED":
        subject, normalized, anchor = (resolution.get("subject"), resolution.get("question"), resolution.get("antecedent_turn_id"))
        if not all(isinstance(value, str) and value.strip() for value in (subject, normalized, anchor)):
            raise ValueError("resolved context requires subject, normalized question, and evidence anchor")
        return {"decision": "CONTINUE_QUERY", "original_question": original_question,
                "normalized_question": normalized, "subject": subject,
                "anchor_turn_id": anchor,
                "resolution_mode": resolution.get("resolution_mode", "IMMEDIATE_ANTECEDENT"),
                "candidate_subjects": []}
    if status == "NEEDS_CONTEXT":
        candidates = resolution.get("candidates", [])
        if not isinstance(candidates, list) or any(not isinstance(item, str) or not item.strip() for item in candidates):
            raise ValueError("ambiguous context candidates must be non-empty subject strings")
        return {"decision": "NEEDS_CLARIFICATION", "original_question": original_question,
                "candidate_subjects": list(candidates),
                "antecedent_turn_id": resolution.get("antecedent_turn_id"),
                "reason": "antecedent is absent or not unique"}
    raise ValueError("unsupported context resolution status")
