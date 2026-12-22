"""Run the authored SEG-11 candidate relationship network fixture."""
import json
from pathlib import Path

from experiments.segmentation11_candidate_relationship_network import build_candidate_relationship_network


def fixture():
    return [
        {"occurrence_id":"overlap-a","candidate_id":"cloud-boat","surface":"云舟","start":0,"end":2,"observation_id":"obs-overlap","event_id":"evt-01","source_node_id":"node-inbox-a","timestamp":"2026-12-01T09:00:00Z","context":"authored-overlap"},
        {"occurrence_id":"overlap-b","candidate_id":"boat-harbor","surface":"舟港","start":1,"end":3,"observation_id":"obs-overlap","event_id":"evt-01","source_node_id":"node-inbox-a","timestamp":"2026-12-01T09:00:00Z","context":"authored-overlap"},
        {"occurrence_id":"contain-outer","candidate_id":"stone-bridge","surface":"青石桥","start":0,"end":3,"observation_id":"obs-contain","event_id":"evt-02","source_node_id":"node-inbox-b","timestamp":"2026-12-02T09:00:00Z","context":"authored-containment"},
        {"occurrence_id":"contain-inner","candidate_id":"green-stone","surface":"青石","start":0,"end":2,"observation_id":"obs-contain","event_id":"evt-02","source_node_id":"node-inbox-b","timestamp":"2026-12-02T09:00:00Z","context":"authored-containment"},
        {"occurrence_id":"compete-a","candidate_id":"candidate-a","surface":"青石桥","start":0,"end":3,"observation_id":"obs-compete","event_id":"evt-03","source_node_id":"node-inbox-c","timestamp":"2026-12-03T09:00:00Z","context":"authored-competition"},
        {"occurrence_id":"compete-b","candidate_id":"candidate-b","surface":"青石桥","start":0,"end":3,"observation_id":"obs-compete","event_id":"evt-03","source_node_id":"node-inbox-c","timestamp":"2026-12-03T09:00:00Z","context":"authored-competition"},
        {"occurrence_id":"repeat-a","candidate_id":"cloud-boat","surface":"云舟","start":0,"end":2,"observation_id":"obs-repeat-a","event_id":"evt-04","source_node_id":"node-inbox-d","timestamp":"2026-12-04T09:00:00Z","context":"authored-repeat"},
        {"occurrence_id":"repeat-b","candidate_id":"cloud-boat","surface":"云舟","start":3,"end":5,"observation_id":"obs-repeat-b","event_id":"evt-05","source_node_id":"node-inbox-e","timestamp":"2026-12-05T09:00:00Z","context":"authored-repeat"},
        {"occurrence_id":"adj-a","candidate_id":"wood-bridge","surface":"木桥","start":0,"end":2,"observation_id":"obs-compose","event_id":"evt-06","source_node_id":"node-inbox-f","timestamp":"2026-12-06T09:00:00Z","context":"authored-composition"},
        {"occurrence_id":"adj-b","candidate_id":"harbor","surface":"星港","start":2,"end":4,"observation_id":"obs-compose","event_id":"evt-06","source_node_id":"node-inbox-f","timestamp":"2026-12-06T09:00:00Z","context":"authored-composition"},
        {"occurrence_id":"co-a","candidate_id":"rain-cloud","surface":"雨云","start":0,"end":2,"observation_id":"obs-cooccur","event_id":"evt-07","source_node_id":"node-inbox-g","timestamp":"2026-12-07T09:00:00Z","context":"authored-cooccurrence"},
        {"occurrence_id":"co-b","candidate_id":"green-stone","surface":"青石","start":5,"end":7,"observation_id":"obs-cooccur","event_id":"evt-07","source_node_id":"node-inbox-g","timestamp":"2026-12-07T09:00:00Z","context":"authored-cooccurrence"},
    ]


def main():
    result = build_candidate_relationship_network(fixture())
    json_path = Path("experiments/results/seg11_candidate_relationship_network_01.json")
    md_path = Path("experiments/results/seg11_candidate_relationship_network_01.md")
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# SEGMENTATION-11 Candidate Relationship Network — Development Run 01", "",
        "**Evidence:** project-authored controlled fixture only.",
        "**Node unit:** candidate occurrence, not deduplicated candidate surface.",
        "**Selection:** none; no winner and no segmentation path is produced.", "",
        "## Relation inventory", "", "| Relation | Edges |", "|---|---:|",
    ]
    for relation, count in result["relation_counts"].items():
        lines.append(f"| {relation} | {count} |")
    lines += ["", f"Occurrences: {len(result['occurrences'])}. Edges: {len(result['edges'])}. Connected components: {len(result['connected_components'])}.", "",
        "## Provenance preservation", "",
        "Every occurrence retains observation_id, event_id, source_node_id, timestamp and context. Relation edges copy both endpoint provenance records. Repeated surface forms from distinct observations remain separate occurrence nodes; copied or repeated records are not treated as independent evidence by this graph.", "",
        "## Interpretation boundary", "",
        "Overlap, containment, same-span competition, adjacency, co-occurrence and cross-observation shared subsequences are structural relations over authored spans. They are not proof of wordhood, morphology, semantic identity, or a correct segmentation. Connected components are graph connectivity only, not lexical classes. No natural-language corpus was downloaded; P2 remains blocked.", ""]
    md_path.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"occurrences":len(result["occurrences"]),"edges":len(result["edges"]),
        "relation_counts":result["relation_counts"],"components":len(result["connected_components"])},
        ensure_ascii=False,sort_keys=True))


if __name__ == "__main__":
    main()
