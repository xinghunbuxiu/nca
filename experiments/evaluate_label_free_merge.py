"""NCA-2.0i: label-free diagnostics for fragmented concept merge proposals."""
from __future__ import annotations
import json, random
from itertools import combinations
from pathlib import Path
from statistics import median
from nca.concepts import ConceptLearner, Observation

DISTANCE_THRESHOLD=2.5
MIN_SUPPORT=3
SEEDS=tuple(range(11,19))
SCENARIOS=("elongated_single_concept","nearby_distinct_concepts","overlapping_distinct_concepts","well_separated_distinct_concepts")
MERGE_THRESHOLDS=(0.75,1.0,1.5,2.0,3.0)
PRIMARY_THRESHOLD=1.5

def _distance(a,b):
    return sum((x-y)**2 for x,y in zip(a,b))**0.5

def make_dataset(seed,scenario):
    rng=random.Random(seed*1009+SCENARIOS.index(scenario)*97)
    rows=[]; labels={}
    def add(group,index,x,y):
        oid=f"s{seed}-g{group}-i{index:03d}"
        rows.append(Observation(oid,(x,y))); labels[oid]=group
    if scenario=="elongated_single_concept":
        for i in range(48):
            add(0,i,-3.8+i*(7.6/47)+rng.gauss(0,.025),rng.gauss(0,.10))
    else:
        if scenario=="nearby_distinct_concepts": centers,sigma=((-1.55,0),(1.55,0)),.16
        elif scenario=="overlapping_distinct_concepts": centers,sigma=((-0.72,0),(0.72,0)),.38
        elif scenario=="well_separated_distinct_concepts": centers,sigma=((-3.5,0),(3.5,0)),.25
        else: raise ValueError(f"unknown scenario: {scenario}")
        for group,(cx,cy) in enumerate(centers):
            for i in range(24):
                add(group,i,cx+rng.gauss(0,sigma),cy+rng.gauss(0,sigma))
    return tuple(rows),labels

def _within_scale(rows):
    nearest=[]
    for row in rows:
        ds=[_distance(row.values,other.values) for other in rows if other.observation_id!=row.observation_id]
        if ds: nearest.append(min(ds))
    return median(nearest) if nearest else 0.0

def propose_merges(concepts,observations,threshold):
    """Use only concept membership and numeric geometry; never labels."""
    if threshold<0: raise ValueError("threshold must be non-negative")
    by_id={r.observation_id:r for r in observations}
    groups={c.concept_id:[by_id[oid] for oid in c.member_ids] for c in concepts}
    ids=sorted(groups); scales={cid:_within_scale(rows) for cid,rows in groups.items()}
    gaps={}; nearest={}
    for left,right in combinations(ids,2):
        gap=min(_distance(a.values,b.values) for a in groups[left] for b in groups[right])
        scale=max(scales[left],scales[right],1e-9); ratio=gap/scale
        gaps[(left,right)]={"gap":gap,"scale":scale,"ratio":ratio}
        for source,target in ((left,right),(right,left)):
            candidate=(gap,target)
            if source not in nearest or candidate<nearest[source]: nearest[source]=candidate
    out=[]
    for (left,right),m in gaps.items():
        mutual=nearest.get(left,(None,None))[1]==right and nearest.get(right,(None,None))[1]==left
        if mutual and m["ratio"]<=threshold:
            out.append({"left":left,"right":right,"gap":m["gap"],"within_scale":m["scale"],"gap_ratio":m["ratio"]})
    return sorted(out,key=lambda x:(x["gap_ratio"],x["left"],x["right"]))

def _partition_after_merges(rows,concepts,proposals):
    parent={c.concept_id:c.concept_id for c in concepts}
    def find(x):
        while parent[x]!=x:
            parent[x]=parent[parent[x]]; x=parent[x]
        return x
    for p in proposals:
        a,b=find(p["left"]),find(p["right"])
        if a!=b: parent[max(a,b)]=min(a,b)
    assigned={r.observation_id:f"unassigned:{r.observation_id}" for r in rows}
    for c in concepts:
        root=find(c.concept_id)
        for oid in c.member_ids: assigned[oid]=root
    return assigned

def _score(rows,labels,assignments):
    tp=fp=fn=0
    for a,b in combinations(rows,2):
        pred=assignments[a.observation_id]==assignments[b.observation_id]
        truth=labels[a.observation_id]==labels[b.observation_id]
        if pred and truth: tp+=1
        elif pred and not truth: fp+=1
        elif not pred and truth: fn+=1
    precision=tp/(tp+fp) if tp+fp else None
    recall=tp/(tp+fn) if tp+fn else None
    f1=2*precision*recall/(precision+recall) if precision is not None and recall is not None and precision+recall else None
    return {"pair_precision":precision,"pair_recall":recall,"pair_f1":f1,"true_positive_pairs":tp,"false_positive_pairs":fp,"false_negative_pairs":fn}

def evaluate_case(seed,scenario):
    rows,labels=make_dataset(seed,scenario)
    learner=ConceptLearner(distance_threshold=DISTANCE_THRESHOLD,min_support=MIN_SUPPORT,max_observations=128)
    concepts=learner.fit(rows)
    baseline={r.observation_id:f"unassigned:{r.observation_id}" for r in rows}
    for c in concepts:
        for oid in c.member_ids: baseline[oid]=c.concept_id
    sweep={}
    for threshold in MERGE_THRESHOLDS:
        proposals=propose_merges(concepts,rows,threshold)
        merged=_partition_after_merges(rows,concepts,proposals)
        sweep[str(threshold)]={"proposal_count":len(proposals),"proposals":proposals,"baseline":_score(rows,labels,baseline),"merged":_score(rows,labels,merged)}
    primary=sweep[str(PRIMARY_THRESHOLD)]
    return {"seed":seed,"scenario":scenario,"observation_count":len(rows),"baseline_concept_count":len(concepts),
            "unassigned_count":len(learner.unassigned_observation_ids),"threshold_sweep":sweep,
            "primary_threshold":PRIMARY_THRESHOLD,"primary_proposal_count":primary["proposal_count"],
            "primary_baseline":primary["baseline"],"primary_merged":primary["merged"]}

def _mean(values):
    values=[v for v in values if v is not None]
    return sum(values)/len(values) if values else None

def run_experiment():
    cases=[evaluate_case(seed,scenario) for scenario in SCENARIOS for seed in SEEDS]
    summary={}
    for scenario in SCENARIOS:
        rs=[x for x in cases if x["scenario"]==scenario]
        summary[scenario]={
            "case_count":len(rs),
            "baseline_concept_count_mean":_mean([x["baseline_concept_count"] for x in rs]),
            "primary_proposal_count_mean":_mean([x["primary_proposal_count"] for x in rs]),
            "baseline_pair_f1_mean":_mean([x["primary_baseline"]["pair_f1"] for x in rs]),
            "baseline_pair_recall_mean":_mean([x["primary_baseline"]["pair_recall"] for x in rs]),
            "merged_pair_f1_mean":_mean([x["primary_merged"]["pair_f1"] for x in rs]),
            "merged_pair_precision_mean":_mean([x["primary_merged"]["pair_precision"] for x in rs]),
            "merged_pair_recall_mean":_mean([x["primary_merged"]["pair_recall"] for x in rs]),
            "false_positive_pairs_total":sum(x["primary_merged"]["false_positive_pairs"] for x in rs),
            "true_positive_pairs_total":sum(x["primary_merged"]["true_positive_pairs"] for x in rs)}
    elongated=summary["elongated_single_concept"]; separated=summary["well_separated_distinct_concepts"]; nearby=summary["nearby_distinct_concepts"]
    assertions={
        "all_scenarios_and_seeds_evaluated":len(cases)==len(SCENARIOS)*len(SEEDS),
        "elongated_group_is_fragmented_by_baseline":elongated["baseline_concept_count_mean"]>1.0,
        "merge_recovers_elongated_pairs":elongated["merged_pair_recall_mean"]>elongated["baseline_pair_recall_mean"],
        "well_separated_groups_not_merged":separated["primary_proposal_count_mean"]==0.0,
        "nearby_distinct_false_merge_rate_is_bounded":nearby["false_positive_pairs_total"]<=10,
        "overlap_false_merge_tradeoff_is_reported":summary["overlapping_distinct_concepts"]["false_positive_pairs_total"]>0 and summary["overlapping_distinct_concepts"]["merged_pair_f1_mean"]<summary["overlapping_distinct_concepts"]["baseline_pair_f1_mean"],
        "threshold_sweep_is_reported":all(len(x["threshold_sweep"])==len(MERGE_THRESHOLDS) for x in cases)}
    result={"experiment":"NCA-2.0i","protocol":{"seeds":list(SEEDS),"scenarios":list(SCENARIOS),
        "merge_thresholds":list(MERGE_THRESHOLDS),"primary_threshold":PRIMARY_THRESHOLD,
        "proposal_uses_only_unlabeled_geometry":True,"hidden_group_labels_used_for_post_fit_scoring_only":True,
        "production_concept_learner_modified":False,"distance_threshold":DISTANCE_THRESHOLD,"min_support":MIN_SUPPORT},
        "summary":summary,"cases":cases,"assertions":assertions,"passed":all(assertions.values())}
    out=Path("experiments/results/nca_2_0i_label_free_merge_diagnostics.json"); out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps({"experiment":result["experiment"],"passed":result["passed"],"summary":summary,"assertions":assertions},indent=2))
    if not result["passed"]: raise SystemExit(1)
    return result

if __name__=="__main__": run_experiment()
