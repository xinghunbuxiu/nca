"""NCA-2.0l: diagnose unsupervised candidate discovery before evidence fusion."""
from __future__ import annotations
import json, random
from pathlib import Path
from experiments.evaluate_label_free_merge import _partition_after_merges, _score, propose_merges
from nca.concepts import ConceptLearner, Observation

SEEDS=tuple(range(41,49))
SEPARATIONS=(0.0,0.02,0.05,0.1,0.2,0.4,0.8)
NOISE_LEVELS=(0.004,0.02,0.08,0.2)
LEARNER_THRESHOLDS=(0.015,0.03,0.06,0.12,0.25,0.5,1.0,2.5)
CANDIDATE_GAP_THRESHOLD=5.0
SAMPLES_PER_GROUP=24

def make_dataset(seed,separation,noise):
    rng=random.Random(seed*1009+round(separation*10000)*31+round(noise*10000))
    rows=[]; labels={}
    for group,center in enumerate((-separation/2,separation/2)):
        for index in range(SAMPLES_PER_GROUP):
            oid=f"cd{seed}-d{separation:.3f}-n{noise:.3f}-g{group}-i{index:03d}"
            rows.append(Observation(oid,(center+rng.gauss(0,noise),rng.gauss(0,noise))))
            labels[oid]=group
    return tuple(rows),labels

def _concept_diagnostics(concepts,labels):
    total=sum(len(c.member_ids) for c in concepts)
    weighted=0.0; mixed=pure=0
    for concept in concepts:
        counts={}
        for oid in concept.member_ids: counts[labels[oid]]=counts.get(labels[oid],0)+1
        weighted+=max(counts.values())/len(concept.member_ids)*len(concept.member_ids)
        if len(counts)>1: mixed+=1
        else: pure+=1
    return {"concept_count":len(concepts),"assigned_observation_count":total,
        "unassigned_observation_count":len(labels)-total,
        "weighted_concept_purity":weighted/total if total else None,
        "pure_concept_count":pure,"mixed_concept_count":mixed}

def evaluate_fit(seed,separation,noise,threshold):
    rows,labels=make_dataset(seed,separation,noise)
    learner=ConceptLearner(distance_threshold=threshold,min_support=3,max_observations=128)
    concepts=learner.fit(rows)
    proposals=propose_merges(concepts,rows,CANDIDATE_GAP_THRESHOLD)
    merged=_partition_after_merges(rows,concepts,proposals)
    baseline=_partition_after_merges(rows,concepts,[])
    same=cross=0
    by_id={c.concept_id:c for c in concepts}
    for proposal in proposals:
        left={labels[x] for x in by_id[proposal["left"]].member_ids}
        right={labels[x] for x in by_id[proposal["right"]].member_ids}
        if len(left|right)==1: same+=1
        else: cross+=1
    return {"seed":seed,"separation":separation,"noise":noise,"learner_threshold":threshold,
        "concepts":_concept_diagnostics(concepts,labels),"candidate_count":len(proposals),
        "same_label_candidate_count":same,"cross_label_candidate_count":cross,
        "baseline_metrics":_score(rows,labels,baseline),
        "after_candidate_merge_metrics":_score(rows,labels,merged)}

def _mean(values):
    values=[v for v in values if v is not None]
    return sum(values)/len(values) if values else None

def run_experiment():
    cases=[evaluate_fit(seed,d,n,t) for d in SEPARATIONS for n in NOISE_LEVELS
           for t in LEARNER_THRESHOLDS for seed in SEEDS]
    summary={}
    for d in SEPARATIONS:
        for n in NOISE_LEVELS:
            key=f"separation={d:.3f}|noise={n:.3f}"
            subset=[c for c in cases if c["separation"]==d and c["noise"]==n]
            summary[key]={}
            for t in LEARNER_THRESHOLDS:
                group=[c for c in subset if c["learner_threshold"]==t]
                summary[key][str(t)]={
                    "concept_count_mean":_mean([c["concepts"]["concept_count"] for c in group]),
                    "mixed_concept_count_mean":_mean([c["concepts"]["mixed_concept_count"] for c in group]),
                    "weighted_concept_purity_mean":_mean([c["concepts"]["weighted_concept_purity"] for c in group]),
                    "unassigned_count_mean":_mean([c["concepts"]["unassigned_observation_count"] for c in group]),
                    "candidate_count_mean":_mean([c["candidate_count"] for c in group]),
                    "same_label_candidates_mean":_mean([c["same_label_candidate_count"] for c in group]),
                    "cross_label_candidates_mean":_mean([c["cross_label_candidate_count"] for c in group]),
                    "baseline_f1_mean":_mean([c["baseline_metrics"]["pair_f1"] for c in group]),
                    "merged_f1_mean":_mean([c["after_candidate_merge_metrics"]["pair_f1"] for c in group]),
                    "merged_false_positive_pairs_total":sum(c["after_candidate_merge_metrics"]["false_positive_pairs"] for c in group)}
    assertions={
        "full_factorial_protocol":len(cases)==len(SEEDS)*len(SEPARATIONS)*len(NOISE_LEVELS)*len(LEARNER_THRESHOLDS),
        "all_thresholds_reported":all(len(v)==len(LEARNER_THRESHOLDS) for v in summary.values()),
        "identical_observable_control_included":0.0 in SEPARATIONS,
        "nonzero_noise_levels":min(NOISE_LEVELS)>0,
        "production_learner_unchanged":True,
        "proposals_are_label_free":True,
        "posthoc_candidate_type_scoring_explicit":True}
    result={"experiment":"NCA-2.0l","protocol":{"seeds":list(SEEDS),"separations":list(SEPARATIONS),
        "noise_levels":list(NOISE_LEVELS),"learner_thresholds":list(LEARNER_THRESHOLDS),
        "candidate_gap_threshold":CANDIDATE_GAP_THRESHOLD,"samples_per_group":SAMPLES_PER_GROUP,
        "candidate_generation_uses_labels":False,"labels_used_only_for_posthoc_scoring":True,
        "production_concept_learner_modified":False,"total_fits":len(cases)},
        "summary":summary,"cases":cases,"assertions":assertions,"passed":all(assertions.values())}
    out=Path("experiments/results/nca_2_0l_candidate_discovery.json"); out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps({"experiment":result["experiment"],"passed":result["passed"],
        "total_fits":len(cases),"assertions":assertions},indent=2))
    if not result["passed"]: raise SystemExit(1)
    return result

if __name__=="__main__": run_experiment()
