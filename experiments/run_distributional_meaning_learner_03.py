"""Authored smoke diagnostic for occurrence-level usage grouping."""
import json
from pathlib import Path
from nca.distributional_meaning_learner import DistributionalMeaningLearner
OBS={
"f1":"我吃苹果","f2":"他吃苹果","f3":"她吃苹果","f4":"我们吃苹果",
"f5":"苹果很好吃","f6":"买苹果吃","f7":"喜欢吃苹果",
"t1":"我用苹果手机","t2":"他用苹果手机","t3":"她用苹果手机","t4":"我们用苹果手机",
"t5":"苹果手机很好用","t6":"购买苹果手机","t7":"喜欢苹果手机",
}
def run():
    learner=DistributionalMeaningLearner(min_occurrences=2,window_radius=3,cluster_threshold=.55)
    fit=learner.fit(OBS,("苹果",)); result=learner.usage_clusters("苹果")
    fruit={f"f{i}" for i in range(1,8)}; phone={f"t{i}" for i in range(1,8)}
    scored=[]
    for group in result["clusters"]:
        ids={item.split(":")[0] for item in group["occurrence_ids"]}
        scored.append({"cluster_id":group["cluster_id"],"size":len(ids),
                       "fruit_count":len(ids & fruit),"phone_count":len(ids & phone),
                       "purity":max(len(ids & fruit),len(ids & phone))/len(ids)})
    return {"experiment":"DISTRIBUTIONAL-MEANING-LEARNER-03","evidence_class":"AUTHORED_SMOKE_FIXTURE_ONLY",
            "fit":fit,"groups":result,"post_fit_evaluation":scored,
            "diagnostic":{"occurrence_count":fit["occurrence_counts"]["苹果"],
              "cluster_count":len(result["clusters"]),
              "all_occurrences_assigned_once":sum(len(g["occurrence_ids"]) for g in result["clusters"])==fit["occurrence_counts"]["苹果"],
              "not_fully_fragmented":len(result["clusters"])<fit["occurrence_counts"]["苹果"],
              "mean_cluster_purity":sum(x["purity"] for x in scored)/len(scored)},
            "limitations":["Authored examples only; labels are evaluator-only and do not establish real-world word senses.",
              "Context clustering is sensitive to corpus composition and threshold.",
              "No sentence-level argument structure or dialogue competence is tested."]}
def main():
    result=run(); path=Path("experiments/results/distributional_meaning_learner_03.json"); path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(result["diagnostic"],ensure_ascii=False,sort_keys=True)); print(f"result: {path}")
if __name__=="__main__": main()
