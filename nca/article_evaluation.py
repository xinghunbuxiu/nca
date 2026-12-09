"""Metrics for source-grounded multi-claim article interpretation.

Exact frame matching is one-to-one: extra unsupported frames reduce precision,
missing frames reduce recall, and abstention remains visible as zero coverage.
Agreement with draft annotations is not proof of truth.
"""
from __future__ import annotations

import json
from typing import Any

from nca.article_relations import RELATION_KINDS
from nca.article_argument_structure import ARGUMENT_ROLES, ARGUMENT_LINK_KINDS

FRAME_FIELDS = (
    "subject", "predicate", "object", "polarity", "modality", "conditions",
    "population_scope", "temporal_scope", "quantitative_qualifiers", "relation_kind",
)


class ArticleEvaluationError(ValueError):
    pass


def _gold_frames(case):
    frames = case.get("expected_frames")
    if frames is None:
        frames = [case.get("expected_frame")]
    if not isinstance(frames, list) or not frames:
        raise ArticleEvaluationError(f"{case.get('id')}: expected_frames must be non-empty")
    for frame in frames:
        if not isinstance(frame, dict) or set(frame) != set(FRAME_FIELDS):
            raise ArticleEvaluationError(f"{case.get('id')}: expected frame fields are invalid")
    return frames


def _normalize_prediction(case_id, prediction):
    if not isinstance(prediction, dict):
        raise ArticleEvaluationError(f"{case_id}: prediction must be an object")

    # Read legacy single-frame records so older archived runs remain scoreable.
    if set(prediction) == {"abstained", "frame", "evidence_start", "evidence_end"}:
        abstained = prediction["abstained"]
        if type(abstained) is not bool:
            raise ArticleEvaluationError(f"{case_id}: abstained must be boolean")
        if abstained:
            if prediction["frame"] is not None or prediction["evidence_start"] is not None or prediction["evidence_end"] is not None:
                raise ArticleEvaluationError(f"{case_id}: abstention must not include a frame or evidence")
            return {"frames": [], "relations": [], "argument_structure": {"nodes": [], "links": []}}
        spans = [{"start": prediction["evidence_start"], "end": prediction["evidence_end"]}]
        frames = [{"frame": prediction["frame"], "evidence_spans": spans}]
        raw_relations = []
    elif set(prediction) in ({"abstained", "frames"}, {"abstained", "frames", "relations"}, {"abstained", "frames", "argument_structure"}, {"abstained", "frames", "relations", "argument_structure"}):
        abstained = prediction["abstained"]
        frames = prediction["frames"]
        if type(abstained) is not bool or not isinstance(frames, list):
            raise ArticleEvaluationError(f"{case_id}: invalid multi-frame prediction")
        if abstained != (len(frames) == 0):
            raise ArticleEvaluationError(f"{case_id}: abstained must match empty frames list")
        raw_relations = prediction.get("relations", [])
        if not isinstance(raw_relations, list):
            raise ArticleEvaluationError(f"{case_id}: relations must be a list")
    else:
        raise ArticleEvaluationError(f"{case_id}: invalid prediction shape")

    normalized = []
    claim_ids = set()
    for index, item in enumerate(frames):
        if not isinstance(item, dict) or set(item) not in ({"frame", "evidence_spans"}, {"claim_id", "frame", "evidence_spans"}):
            raise ArticleEvaluationError(f"{case_id}: frame prediction {index} has invalid shape")
        frame = item["frame"]
        spans = item["evidence_spans"]
        if not isinstance(frame, dict) or set(frame) != set(FRAME_FIELDS):
            raise ArticleEvaluationError(f"{case_id}: predicted frame fields are invalid")
        if not isinstance(spans, list) or not spans:
            raise ArticleEvaluationError(f"{case_id}: each frame requires evidence spans")
        for span in spans:
            if not isinstance(span, dict) or set(span) != {"start", "end"}:
                raise ArticleEvaluationError(f"{case_id}: invalid evidence span")
            start, end = span["start"], span["end"]
            if type(start) is not int or type(end) is not int or start < 0 or end <= start:
                raise ArticleEvaluationError(f"{case_id}: invalid evidence offsets")
        claim_id = item.get("claim_id")
        if claim_id is not None:
            if not isinstance(claim_id, str) or not claim_id.strip() or claim_id in claim_ids:
                raise ArticleEvaluationError(f"{case_id}: claim IDs must be unique non-empty strings")
            claim_ids.add(claim_id)
        normalized.append({"claim_id": claim_id, "frame": frame, "evidence_spans": spans})
    relations = []
    seen_relations = set()
    for index, relation in enumerate(raw_relations):
        required = {"relation_id", "source_claim_id", "target_claim_id", "relation_kind", "evidence_spans"}
        if not isinstance(relation, dict) or set(relation) != required:
            raise ArticleEvaluationError(f"{case_id}: relation prediction {index} has invalid shape")
        source_id, target_id = relation["source_claim_id"], relation["target_claim_id"]
        if source_id not in claim_ids or target_id not in claim_ids:
            raise ArticleEvaluationError(f"{case_id}: relation references an unknown predicted claim")
        if source_id == target_id:
            raise ArticleEvaluationError(f"{case_id}: relation cannot reference itself")
        if relation["relation_kind"] not in RELATION_KINDS:
            raise ArticleEvaluationError(f"{case_id}: unsupported predicted relation kind")
        if not isinstance(relation["relation_id"], str) or not relation["relation_id"].strip():
            raise ArticleEvaluationError(f"{case_id}: relation_id must be non-empty")
        edge = (source_id, relation["relation_kind"], target_id)
        if edge in seen_relations:
            raise ArticleEvaluationError(f"{case_id}: duplicate predicted relation")
        seen_relations.add(edge)
        spans = relation["evidence_spans"]
        if not isinstance(spans, list) or not spans:
            raise ArticleEvaluationError(f"{case_id}: relation requires evidence spans")
        for span in spans:
            if not isinstance(span, dict) or set(span) != {"start", "end"}:
                raise ArticleEvaluationError(f"{case_id}: invalid relation evidence span")
            if type(span["start"]) is not int or type(span["end"]) is not int or span["start"] < 0 or span["end"] <= span["start"]:
                raise ArticleEvaluationError(f"{case_id}: invalid relation evidence offsets")
        relations.append(relation)
    raw_argument = prediction.get("argument_structure", {"nodes": [], "links": []})
    if not isinstance(raw_argument, dict) or set(raw_argument) != {"nodes", "links"}:
        raise ArticleEvaluationError(f"{case_id}: argument_structure must contain nodes and links")
    raw_nodes, raw_links = raw_argument["nodes"], raw_argument["links"]
    if not isinstance(raw_nodes, list) or not isinstance(raw_links, list):
        raise ArticleEvaluationError(f"{case_id}: argument nodes and links must be lists")
    argument_nodes, argument_links, node_claim_ids = [], [], set()
    for index, node in enumerate(raw_nodes):
        required = {"node_id", "claim_id", "roles", "evidence_spans"}
        if not isinstance(node, dict) or set(node) not in (required, required | {"attribution"}):
            raise ArticleEvaluationError(f"{case_id}: argument node {index} has invalid shape")
        claim_id, roles = node["claim_id"], node["roles"]
        if claim_id not in claim_ids or claim_id in node_claim_ids:
            raise ArticleEvaluationError(f"{case_id}: argument node has unknown or duplicate claim")
        if not isinstance(node["node_id"], str) or not node["node_id"].strip():
            raise ArticleEvaluationError(f"{case_id}: argument node ID must be non-empty")
        if not isinstance(roles, list) or not roles or any(role not in ARGUMENT_ROLES for role in roles):
            raise ArticleEvaluationError(f"{case_id}: invalid argument node roles")
        if len(set(roles)) != len(roles) or ("UNRESOLVED" in roles and len(roles) != 1):
            raise ArticleEvaluationError(f"{case_id}: argument node roles are ambiguous or duplicated")
        spans = node["evidence_spans"]
        if not isinstance(spans, list) or not spans:
            raise ArticleEvaluationError(f"{case_id}: argument node requires evidence spans")
        for span in spans:
            if not isinstance(span, dict) or set(span) != {"start", "end"} or type(span.get("start")) is not int or type(span.get("end")) is not int or span["start"] < 0 or span["end"] <= span["start"]:
                raise ArticleEvaluationError(f"{case_id}: invalid argument node evidence offsets")
        attribution = node.get("attribution", "UNRESOLVED")
        if attribution not in {"AUTHOR_STATED", "INTERPRETER_INFERRED", "UNRESOLVED"}:
            raise ArticleEvaluationError(f"{case_id}: unsupported argument attribution")
        argument_nodes.append({"node_id": node["node_id"], "claim_id": claim_id, "roles": roles, "evidence_spans": spans, "attribution": attribution})
        node_claim_ids.add(claim_id)
    link_ids, edges = set(), set()
    for index, link in enumerate(raw_links):
        required = {"link_id", "source_claim_id", "target_claim_id", "link_kind", "evidence_spans"}
        if not isinstance(link, dict) or set(link) != required:
            raise ArticleEvaluationError(f"{case_id}: argument link {index} has invalid shape")
        source_id, target_id, kind = link["source_claim_id"], link["target_claim_id"], link["link_kind"]
        if source_id not in node_claim_ids or target_id not in node_claim_ids or source_id == target_id:
            raise ArticleEvaluationError(f"{case_id}: argument link has unresolved or identical endpoints")
        if kind not in ARGUMENT_LINK_KINDS:
            raise ArticleEvaluationError(f"{case_id}: unsupported argument link kind")
        if not isinstance(link["link_id"], str) or not link["link_id"].strip() or link["link_id"] in link_ids:
            raise ArticleEvaluationError(f"{case_id}: duplicate or invalid argument link ID")
        edge = (source_id, kind, target_id)
        if edge in edges:
            raise ArticleEvaluationError(f"{case_id}: duplicate directed argument link")
        spans = link["evidence_spans"]
        if not isinstance(spans, list) or not spans:
            raise ArticleEvaluationError(f"{case_id}: argument link requires evidence spans")
        for span in spans:
            if not isinstance(span, dict) or set(span) != {"start", "end"} or type(span.get("start")) is not int or type(span.get("end")) is not int or span["start"] < 0 or span["end"] <= span["start"]:
                raise ArticleEvaluationError(f"{case_id}: invalid argument link evidence offsets")
        argument_links.append(link)
        link_ids.add(link["link_id"])
        edges.add(edge)
    return {"frames": normalized, "relations": relations, "argument_structure": {"nodes": argument_nodes, "links": argument_links}}


def _frame_key(frame):
    return json.dumps(frame, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def score_article_interpretation(cases: list[dict[str, Any]],
                                 predictions: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if not isinstance(cases, list) or not cases:
        raise ArticleEvaluationError("cases must be a non-empty list")
    by_id = {}
    for case in cases:
        if not isinstance(case, dict):
            raise ArticleEvaluationError("each case must be an object")
        case_id = case.get("id")
        if not isinstance(case_id, str) or not case_id.strip() or case_id in by_id:
            raise ArticleEvaluationError("case IDs must be unique non-empty strings")
        article = case.get("article_text")
        if not isinstance(article, str) or not article.strip():
            raise ArticleEvaluationError(f"{case_id}: article_text is required")
        for frame in _gold_frames(case):
            pass
        # Existing single-frame fixtures use one exact gold quotation.
        if "quote" in case:
            start, end = case.get("evidence_start"), case.get("evidence_end")
            if type(start) is not int or type(end) is not int or start < 0 or end <= start or end > len(article):
                raise ArticleEvaluationError(f"{case_id}: invalid gold evidence offsets")
            if article[start:end] != case.get("quote"):
                raise ArticleEvaluationError(f"{case_id}: gold evidence does not match source")
        by_id[case_id] = case

    if not isinstance(predictions, dict) or set(predictions) != set(by_id):
        raise ArticleEvaluationError("prediction IDs must exactly match benchmark cases")

    total_gold = total_predicted = total_matched = total_evidence_exact = 0
    total_gold_relations = total_predicted_relations = total_matched_relations = 0
    total_gold_roles = total_predicted_roles = total_matched_roles = 0
    total_gold_argument_links = total_predicted_argument_links = total_matched_argument_links = 0
    attempted_cases = gold_evidence_cases = gold_evidence_covered = valid_evidence_cases = 0
    per_case = {}
    field_correct = {name: 0 for name in FRAME_FIELDS}
    field_total = {name: 0 for name in FRAME_FIELDS}
    per_phenomenon = {}

    for case_id, case in by_id.items():
        gold = _gold_frames(case)
        normalized_prediction = _normalize_prediction(case_id, predictions[case_id])
        predicted = normalized_prediction["frames"]
        predicted_relations = normalized_prediction["relations"]
        predicted_argument = normalized_prediction["argument_structure"]
        article = case["article_text"]
        attempted_cases += int(bool(predicted))
        for item in predicted:
            if any(span["end"] > len(article) for span in item["evidence_spans"]):
                raise ArticleEvaluationError(f"{case_id}: predicted evidence outside source")
        for relation in predicted_relations:
            if any(span["end"] > len(article) for span in relation["evidence_spans"]):
                raise ArticleEvaluationError(f"{case_id}: relation evidence outside source")
        for node in predicted_argument["nodes"]:
            if any(span["end"] > len(article) for span in node["evidence_spans"]):
                raise ArticleEvaluationError(f"{case_id}: argument node evidence outside source")
        for link in predicted_argument["links"]:
            if any(span["end"] > len(article) for span in link["evidence_spans"]):
                raise ArticleEvaluationError(f"{case_id}: argument link evidence outside source")
        phenomenon = case.get("phenomenon", "unspecified")
        bucket = per_phenomenon.setdefault(phenomenon, {"cases": 0, "gold": 0, "predicted": 0, "matched": 0, "attempted": 0, "evidence_exact": 0, "evidence_covered": 0})
        bucket["cases"] += 1
        bucket["gold"] += len(gold)
        bucket["predicted"] += len(predicted)
        bucket["attempted"] += int(bool(predicted))
        total_gold += len(gold)
        total_predicted += len(predicted)

        # Exact semantic matches are consumed one-to-one; duplicate predictions
        # cannot claim credit for the same gold annotation more than once.
        unmatched = list(range(len(gold)))
        matched_pairs = []
        unmatched_predictions = []
        for pred_index, pred in enumerate(predicted):
            key = _frame_key(pred["frame"])
            match_index = next((idx for idx in unmatched if _frame_key(gold[idx]) == key), None)
            if match_index is not None:
                unmatched.remove(match_index)
                matched_pairs.append((pred_index, match_index))
            else:
                unmatched_predictions.append(pred_index)
        matched = len(matched_pairs)
        total_matched += matched
        bucket["matched"] += matched

        # Diagnostic alignment: after exact matches are reserved, pair remaining
        # predictions with the closest remaining gold frame by field agreement.
        # This does not affect precision/recall/F1 or count a claim as matched.
        aligned_pairs = list(matched_pairs)
        for pred_index in unmatched_predictions:
            if not unmatched:
                break
            best_index = max(
                unmatched,
                key=lambda idx: (
                    sum(predicted[pred_index]["frame"][field] == gold[idx][field]
                        for field in FRAME_FIELDS),
                    -idx,
                ),
            )
            unmatched.remove(best_index)
            aligned_pairs.append((pred_index, best_index))
        for pred_index, gold_index in aligned_pairs:
            predicted_frame = predicted[pred_index]["frame"]
            for name in FRAME_FIELDS:
                field_total[name] += 1
                field_correct[name] += int(predicted_frame[name] == gold[gold_index][name])

        exact_evidence = 0
        for pred_index, gold_index in matched_pairs:
            pred = predicted[pred_index]
            if "evidence_start" in case:
                gs, ge = case["evidence_start"], case["evidence_end"]
                spans = pred["evidence_spans"]
                valid = all(span["end"] <= len(article) for span in spans)
                covered = valid and any(span["start"] <= gs and span["end"] >= ge for span in spans)
                exact = valid and any(span["start"] == gs and span["end"] == ge for span in spans)
                gold_evidence_cases += 1
                valid_evidence_cases += int(valid)
                gold_evidence_covered += int(covered)
                exact_evidence += int(exact)
                total_evidence_exact += int(exact)
                bucket["evidence_exact"] += int(exact)
                bucket["evidence_covered"] += int(covered)

        # Relation endpoints receive credit only when both predicted claims have
        # exact one-to-one matches to gold claims. A relation between an unmatched
        # claim cannot accidentally match a gold edge.
        expected_relations = case.get("expected_relations", [])
        if not isinstance(expected_relations, list):
            raise ArticleEvaluationError(f"{case_id}: expected_relations must be a list")
        gold_edges = set()
        for relation in expected_relations:
            if not isinstance(relation, dict) or set(relation) != {"source_claim_index", "target_claim_index", "relation_kind"}:
                raise ArticleEvaluationError(f"{case_id}: expected relation shape is invalid")
            source_index, target_index = relation["source_claim_index"], relation["target_claim_index"]
            if (type(source_index) is not int or type(target_index) is not int
                or source_index < 0 or target_index < 0
                or source_index >= len(gold) or target_index >= len(gold)
                or source_index == target_index):
                raise ArticleEvaluationError(f"{case_id}: expected relation claim index is invalid")
            if relation["relation_kind"] not in RELATION_KINDS:
                raise ArticleEvaluationError(f"{case_id}: unsupported expected relation kind")
            edge = (source_index, relation["relation_kind"], target_index)
            if edge in gold_edges:
                raise ArticleEvaluationError(f"{case_id}: duplicate expected relation")
            gold_edges.add(edge)
        pred_id_to_gold_index = {
            predicted[pred_index]["claim_id"]: gold_index
            for pred_index, gold_index in matched_pairs
            if predicted[pred_index]["claim_id"] is not None
        }
        predicted_edges = []
        for relation in predicted_relations:
            source_index = pred_id_to_gold_index.get(relation["source_claim_id"])
            target_index = pred_id_to_gold_index.get(relation["target_claim_id"])
            if source_index is not None and target_index is not None:
                predicted_edges.append((source_index, relation["relation_kind"], target_index))
            else:
                predicted_edges.append(None)
        remaining_gold_edges = set(gold_edges)
        relation_matches = 0
        for edge in predicted_edges:
            if edge is not None and edge in remaining_gold_edges:
                remaining_gold_edges.remove(edge)
                relation_matches += 1
        relation_precision = relation_matches / len(predicted_relations) if predicted_relations else 0.0
        relation_recall = relation_matches / len(gold_edges) if gold_edges else 0.0
        relation_f1 = (
            2 * relation_precision * relation_recall / (relation_precision + relation_recall)
            if relation_precision + relation_recall else 0.0
        )
        total_gold_relations += len(gold_edges)
        total_predicted_relations += len(predicted_relations)
        total_matched_relations += relation_matches

        expected_argument = case.get("expected_argument_structure", {"nodes": [], "links": []})
        if not isinstance(expected_argument, dict) or set(expected_argument) != {"nodes", "links"}:
            raise ArticleEvaluationError(f"{case_id}: expected_argument_structure must contain nodes and links")
        if not isinstance(expected_argument["nodes"], list) or not isinstance(expected_argument["links"], list):
            raise ArticleEvaluationError(f"{case_id}: expected argument nodes and links must be lists")
        gold_role_pairs, gold_argument_nodes = set(), set()
        for node in expected_argument["nodes"]:
            if not isinstance(node, dict) or set(node) != {"claim_index", "roles"}:
                raise ArticleEvaluationError(f"{case_id}: expected argument node shape is invalid")
            idx, roles = node["claim_index"], node["roles"]
            if type(idx) is not int or idx < 0 or idx >= len(gold) or idx in gold_argument_nodes:
                raise ArticleEvaluationError(f"{case_id}: expected argument claim index is invalid or duplicated")
            if not isinstance(roles, list) or not roles or any(role not in ARGUMENT_ROLES for role in roles):
                raise ArticleEvaluationError(f"{case_id}: expected argument roles are invalid")
            if len(set(roles)) != len(roles) or ("UNRESOLVED" in roles and len(roles) != 1):
                raise ArticleEvaluationError(f"{case_id}: expected argument roles are ambiguous")
            gold_argument_nodes.add(idx)
            gold_role_pairs.update((idx, role) for role in roles)
        gold_argument_edges = set()
        for link in expected_argument["links"]:
            if not isinstance(link, dict) or set(link) != {"source_claim_index", "target_claim_index", "link_kind"}:
                raise ArticleEvaluationError(f"{case_id}: expected argument link shape is invalid")
            source, target, kind = link["source_claim_index"], link["target_claim_index"], link["link_kind"]
            if type(source) is not int or type(target) is not int or source not in gold_argument_nodes or target not in gold_argument_nodes or source == target or kind not in ARGUMENT_LINK_KINDS:
                raise ArticleEvaluationError(f"{case_id}: expected argument link endpoints or kind are invalid")
            edge = (source, kind, target)
            if edge in gold_argument_edges:
                raise ArticleEvaluationError(f"{case_id}: duplicate expected argument link")
            gold_argument_edges.add(edge)
        pred_claim_to_gold = {predicted[p]["claim_id"]: g for p, g in matched_pairs if predicted[p]["claim_id"] is not None}
        predicted_role_pairs = set()
        for node in predicted_argument["nodes"]:
            gold_index = pred_claim_to_gold.get(node["claim_id"])
            if gold_index is not None:
                predicted_role_pairs.update((gold_index, role) for role in node["roles"])
            else:
                predicted_role_pairs.update((None, role) for role in node["roles"])
        role_matches = len(gold_role_pairs & predicted_role_pairs)
        predicted_role_count = sum(len(node["roles"]) for node in predicted_argument["nodes"])
        role_precision = role_matches / predicted_role_count if predicted_role_count else 0.0
        role_recall = role_matches / len(gold_role_pairs) if gold_role_pairs else 0.0
        role_f1 = 2 * role_precision * role_recall / (role_precision + role_recall) if role_precision + role_recall else 0.0
        predicted_argument_edges = []
        for link in predicted_argument["links"]:
            source = pred_claim_to_gold.get(link["source_claim_id"])
            target = pred_claim_to_gold.get(link["target_claim_id"])
            predicted_argument_edges.append((source, link["link_kind"], target) if source is not None and target is not None else None)
        remaining_argument_edges = set(gold_argument_edges)
        argument_link_matches = 0
        for edge in predicted_argument_edges:
            if edge is not None and edge in remaining_argument_edges:
                remaining_argument_edges.remove(edge)
                argument_link_matches += 1
        argument_link_precision = argument_link_matches / len(predicted_argument_edges) if predicted_argument_edges else 0.0
        argument_link_recall = argument_link_matches / len(gold_argument_edges) if gold_argument_edges else 0.0
        argument_link_f1 = 2 * argument_link_precision * argument_link_recall / (argument_link_precision + argument_link_recall) if argument_link_precision + argument_link_recall else 0.0
        total_gold_roles += len(gold_role_pairs)
        total_predicted_roles += predicted_role_count
        total_matched_roles += role_matches
        total_gold_argument_links += len(gold_argument_edges)
        total_predicted_argument_links += len(predicted_argument_edges)
        total_matched_argument_links += argument_link_matches

        per_case[case_id] = {
            "gold_claims": len(gold),
            "predicted_claims": len(predicted),
            "matched_claims": matched,
            "unsupported_claims": len(predicted) - matched,
            "missed_claims": len(gold) - matched,
            "exact_evidence_matches": exact_evidence,
            "gold_relations": len(gold_edges),
            "predicted_relations": len(predicted_relations),
            "matched_relations": relation_matches,
            "unsupported_relations": len(predicted_relations) - relation_matches,
            "missed_relations": len(gold_edges) - relation_matches,
            "relation_precision": relation_precision,
            "relation_recall": relation_recall,
            "relation_f1": relation_f1,
            "gold_argument_roles": len(gold_role_pairs),
            "predicted_argument_roles": predicted_role_count,
            "matched_argument_roles": role_matches,
            "unsupported_argument_roles": predicted_role_count - role_matches,
            "missed_argument_roles": len(gold_role_pairs) - role_matches,
            "argument_role_precision": role_precision,
            "argument_role_recall": role_recall,
            "argument_role_f1": role_f1,
            "gold_argument_links": len(gold_argument_edges),
            "predicted_argument_links": len(predicted_argument_edges),
            "matched_argument_links": argument_link_matches,
            "unsupported_argument_links": len(predicted_argument_edges) - argument_link_matches,
            "missed_argument_links": len(gold_argument_edges) - argument_link_matches,
            "argument_link_precision": argument_link_precision,
            "argument_link_recall": argument_link_recall,
            "argument_link_f1": argument_link_f1,
        }

    precision = total_matched / total_predicted if total_predicted else 0.0
    recall = total_matched / total_gold if total_gold else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "benchmark_size": len(by_id),
        "gold_claim_count": total_gold,
        "predicted_claim_count": total_predicted,
        "matched_claim_count": total_matched,
        "unsupported_claim_count": total_predicted - total_matched,
        "missed_claim_count": total_gold - total_matched,
        "claim_precision": precision,
        "claim_recall": recall,
        "claim_f1": f1,
        "gold_relation_count": total_gold_relations,
        "predicted_relation_count": total_predicted_relations,
        "matched_relation_count": total_matched_relations,
        "unsupported_relation_count": total_predicted_relations - total_matched_relations,
        "missed_relation_count": total_gold_relations - total_matched_relations,
        "relation_precision": total_matched_relations / total_predicted_relations if total_predicted_relations else 0.0,
        "relation_recall": total_matched_relations / total_gold_relations if total_gold_relations else 0.0,
        "relation_f1": (
            2 * (total_matched_relations / total_predicted_relations) * (total_matched_relations / total_gold_relations)
            / ((total_matched_relations / total_predicted_relations) + (total_matched_relations / total_gold_relations))
            if total_predicted_relations and total_gold_relations and total_matched_relations else 0.0
        ),
        "gold_argument_role_count": total_gold_roles,
        "predicted_argument_role_count": total_predicted_roles,
        "matched_argument_role_count": total_matched_roles,
        "unsupported_argument_role_count": total_predicted_roles - total_matched_roles,
        "missed_argument_role_count": total_gold_roles - total_matched_roles,
        "argument_role_precision": total_matched_roles / total_predicted_roles if total_predicted_roles else 0.0,
        "argument_role_recall": total_matched_roles / total_gold_roles if total_gold_roles else 0.0,
        "argument_role_f1": 2 * (total_matched_roles / total_predicted_roles) * (total_matched_roles / total_gold_roles) / ((total_matched_roles / total_predicted_roles) + (total_matched_roles / total_gold_roles)) if total_predicted_roles and total_gold_roles and total_matched_roles else 0.0,
        "gold_argument_link_count": total_gold_argument_links,
        "predicted_argument_link_count": total_predicted_argument_links,
        "matched_argument_link_count": total_matched_argument_links,
        "unsupported_argument_link_count": total_predicted_argument_links - total_matched_argument_links,
        "missed_argument_link_count": total_gold_argument_links - total_matched_argument_links,
        "argument_link_precision": total_matched_argument_links / total_predicted_argument_links if total_predicted_argument_links else 0.0,
        "argument_link_recall": total_matched_argument_links / total_gold_argument_links if total_gold_argument_links else 0.0,
        "argument_link_f1": 2 * (total_matched_argument_links / total_predicted_argument_links) * (total_matched_argument_links / total_gold_argument_links) / ((total_matched_argument_links / total_predicted_argument_links) + (total_matched_argument_links / total_gold_argument_links)) if total_predicted_argument_links and total_gold_argument_links and total_matched_argument_links else 0.0,
        "coverage": sum(bool(_normalize_prediction(k, predictions[k])["frames"]) for k in by_id) / len(by_id),
        "abstention_rate": sum(not bool(_normalize_prediction(k, predictions[k])["frames"]) for k in by_id) / len(by_id),
        "frame_field_accuracy": (sum(field_correct.values()) / sum(field_total.values()) if sum(field_total.values()) else 0.0),
        "per_field_accuracy": {name: field_correct[name] / field_total[name] if field_total[name] else 0.0 for name in FRAME_FIELDS},
        "exact_frame_accuracy_on_attempted": total_matched / attempted_cases if attempted_cases else 0.0,
        "exact_frame_accuracy_over_all_cases": total_matched / len(by_id),
        "exact_evidence_match_rate_on_attempted": total_evidence_exact / attempted_cases if attempted_cases else 0.0,
        "exact_evidence_match_rate_over_all_cases": total_evidence_exact / len(by_id),
        "gold_evidence_coverage_rate_on_attempted": gold_evidence_covered / attempted_cases if attempted_cases else 0.0,
        "gold_evidence_coverage_rate_over_all_cases": gold_evidence_covered / len(by_id),
        "valid_evidence_rate_on_attempted": valid_evidence_cases / attempted_cases if attempted_cases else 0.0,
        "frame_field_accuracy_on_matched_claims": (
            sum(field_correct.values()) / sum(field_total.values()) if sum(field_total.values()) else 0.0
        ),
        "per_field_accuracy_on_matched_claims": {
            name: field_correct[name] / field_total[name] if field_total[name] else 0.0
            for name in FRAME_FIELDS
        },
        "exact_evidence_match_rate_on_matched_claims": (
            total_evidence_exact / total_matched if total_matched else 0.0
        ),
        "per_case": per_case,
        "per_phenomenon": {
            name: {
                "cases": value["cases"],
                "total": value["cases"],
                "coverage": value["attempted"] / value["cases"],
                "exact_frame_accuracy_on_attempted": value["matched"] / value["attempted"] if value["attempted"] else 0.0,
                "exact_frame_accuracy_over_all_cases": value["matched"] / value["cases"],
                "exact_evidence_match_rate_over_all_cases": value["evidence_exact"] / value["cases"],
                "gold_evidence_coverage_rate_over_all_cases": value["evidence_covered"] / value["cases"],
                "gold_claims": value["gold"],
                "predicted_claims": value["predicted"],
                "matched_claims": value["matched"],
                "precision": value["matched"] / value["predicted"] if value["predicted"] else 0.0,
                "recall": value["matched"] / value["gold"] if value["gold"] else 0.0,
            }
            for name, value in sorted(per_phenomenon.items())
        },
        "limitations": [
            "The six-case draft is too small for general capability claims.",
            "Gold annotations require independent review before qualification use.",
            "Do not expose benchmark cases to the model being evaluated; otherwise the run is not blind.",
            "Exact frame agreement is annotation agreement, not proof that a claim is true.",
            "Field accuracy is reported only on exactly matched claims; claim precision and recall penalize extras and omissions.",
        ],
    }


def score_reviewed_article_benchmark(
    benchmark: dict[str, Any],
    predictions: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Score only a benchmark with auditable independent annotation and adjudication.

    This is a provenance gate, not cryptographic proof that reviewers acted
    independently. The referenced annotation records must be retained outside
    the model-visible benchmark package.
    """
    if not isinstance(benchmark, dict):
        raise ArticleEvaluationError("benchmark must be an object")
    if benchmark.get("annotation_status") != "ADJUDICATED":
        raise ArticleEvaluationError("benchmark is not independently adjudicated")
    cases = benchmark.get("cases")
    if not isinstance(cases, list) or not cases:
        raise ArticleEvaluationError("benchmark cases must be a non-empty list")
    case_ids = [case.get("id") for case in cases if isinstance(case, dict)]
    if len(case_ids) != len(cases) or any(not isinstance(value, str) or not value.strip() for value in case_ids):
        raise ArticleEvaluationError("benchmark case IDs are invalid")
    if len(set(case_ids)) != len(case_ids):
        raise ArticleEvaluationError("benchmark case IDs must be unique")

    review = benchmark.get("annotation_review")
    required = {"protocol_version", "independent_annotations", "adjudicator_id",
                "adjudication_record", "reviewed_case_ids"}
    if not isinstance(review, dict) or set(review) != required:
        raise ArticleEvaluationError("annotation_review manifest is incomplete")
    if review["protocol_version"] != "1.0":
        raise ArticleEvaluationError("unsupported annotation review protocol")
    annotations = review["independent_annotations"]
    if not isinstance(annotations, list) or len(annotations) != 2:
        raise ArticleEvaluationError("exactly two independent annotations are required")
    annotator_ids, annotation_records = set(), set()
    for annotation in annotations:
        if not isinstance(annotation, dict) or set(annotation) != {"annotator_id", "record_id", "sha256"}:
            raise ArticleEvaluationError("independent annotation reference is invalid")
        annotator_id, record_id, digest = annotation["annotator_id"], annotation["record_id"], annotation["sha256"]
        if not isinstance(annotator_id, str) or not annotator_id.strip() or annotator_id in annotator_ids:
            raise ArticleEvaluationError("independent annotators must have distinct IDs")
        if not isinstance(record_id, str) or not record_id.strip() or record_id in annotation_records:
            raise ArticleEvaluationError("independent annotation records must be distinct")
        if not isinstance(digest, str) or len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
            raise ArticleEvaluationError("independent annotation SHA-256 is invalid")
        annotator_ids.add(annotator_id)
        annotation_records.add(record_id)
    adjudicator = review["adjudicator_id"]
    if not isinstance(adjudicator, str) or not adjudicator.strip() or adjudicator in annotator_ids:
        raise ArticleEvaluationError("adjudicator must be distinct from both annotators")
    adjudication = review["adjudication_record"]
    if not isinstance(adjudication, dict) or set(adjudication) != {"record_id", "sha256"}:
        raise ArticleEvaluationError("adjudication record reference is invalid")
    if not isinstance(adjudication["record_id"], str) or not adjudication["record_id"].strip():
        raise ArticleEvaluationError("adjudication record ID is required")
    if adjudication["record_id"] in annotation_records:
        raise ArticleEvaluationError("adjudication record must be distinct from annotation records")
    digest = adjudication["sha256"]
    if not isinstance(digest, str) or len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
        raise ArticleEvaluationError("adjudication record SHA-256 is invalid")
    reviewed = review["reviewed_case_ids"]
    if (not isinstance(reviewed, list)
        or any(not isinstance(value, str) or not value.strip() for value in reviewed)
        or len(set(reviewed)) != len(reviewed)
        or set(reviewed) != set(case_ids)):
        raise ArticleEvaluationError("every benchmark case must have an adjudication record")
    result = score_article_interpretation(cases, predictions)
    result["annotation_status"] = "ADJUDICATED"
    result["annotation_protocol_version"] = review["protocol_version"]
    result["annotation_reviewed_case_count"] = len(reviewed)
    result["annotation_review_provenance"] = "manifest_references_only_not_independently_verified"
    return result
