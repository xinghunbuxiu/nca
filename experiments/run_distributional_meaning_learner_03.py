"""Authored smoke diagnostic for occurrence-level usage grouping."""
import json
from pathlib import Path
from nca.distributional_meaning_learner import DistributionalMeaningLearner
OBS={"p1":"我吃苹果","p2":"他买苹果","p3":"苹果很好吃","m1":"苹果手机很好用","m2":"我使用苹果手机","m3":"苹果发布新手机"}
def run():
    learner=DistributionalMeaningLearner(min_occurrences=2,window_radius=3,cluster_threshold=.7)
    fit=learner.fit(OBS,("苹果",)); groups=learner.usage_clusters("苹果")
    return {"experiment":"DISTRIBUTIONAL-MEANING-LEARNER-03","evidence_class":"AUTHORED_SMOKE_FIXTURE_ONLY","fit":fit,"groups":groups,
            "diagnostic":{"occurrence_count":fit["occurrence_counts"]["苹果"],"cluster_count":len(groups["clusters"]),
            "all_occurrences_assigned_once":sum(len(g["occurrence_ids"]) for g in groups["clusters"])==fit["occurrence_counts"]["苹果"]},
            "limitations":["Authored fixture only; not natural-language evidence.","Clusters are contextual groups, not verified senses.","No sentence-level argument structure or dialogue competence is tested."]}
def main():
    result=run(); path=Path("experiments/results/distributional_meaning_learner_03.json"); path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(result["diagnostic"],ensure_ascii=False,sort_keys=True)); print(f"result: {path}")
if __name__=="__main__": main()
