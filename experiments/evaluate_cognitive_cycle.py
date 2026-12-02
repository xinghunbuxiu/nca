"""Deterministic demonstration of the first integrated symbolic cognition loop."""
import json
from pathlib import Path
from nca.cognitive_cycle import CognitiveCycle

def run():
    c=CognitiveCycle()
    learned=c.observe("植物属于生物。植物需要水。树属于植物。动物属于生物。","curated-child-science-seed-v1")
    membership=c.ask("树属于生物吗？")
    inherited=c.ask("树需要水吗？")
    unknown=c.ask("树需要土壤吗？")
    c.observe("树不需要水。","synthetic-counterexample")
    conflict=c.ask("树需要水吗？")
    restored=CognitiveCycle.restore(c.snapshot())
    after=restored.ask("树属于生物吗？")
    checks={
      "four_facts_learned":learned["new_fact_count"]==4,
      "transitive_inference":membership["status"]=="DERIVED",
      "inherited_requirement":inherited["status"]=="DERIVED",
      "unsupported_stays_unknown":unknown["status"]=="UNKNOWN",
      "counterexample_surfaces_conflict":conflict["status"]=="CONFLICT",
      "restart_preserves_knowledge":after["status"]=="DERIVED",
      "event_sequence_contiguous":[e["sequence"] for e in restored.events]==list(range(1,len(restored.events)+1))}
    return {"experiment":"NCA-2.0x first integrated symbolic cognition cycle",
      "scope":"four explicit Chinese facts, two existing inference rules, synthetic counterexample",
      "pipeline":["observe","parse","store evidence","infer","accept counter-evidence","surface conflict/unknown","snapshot","restore"],
      "fact_count":len(restored.memory.facts),"event_count":len(restored.events),
      "questions":{"tree_is_living":membership,"tree_needs_water":inherited,"tree_needs_soil":unknown,
                   "tree_needs_water_after_counterexample":conflict},
      "assertions":checks,"all_assertions_pass":all(checks.values()),
      "limitations":["Narrow explicit Chinese grammar only.","No induction of general rules from unrestricted text.",
       "No vision, causal model, neural model, or general intelligence claim.",
       "Numeric concept clustering and supervised feature rules remain separate components."]}
def main():
    result=run(); p=Path("experiments/results/nca_2_0x_cognitive_cycle.json"); p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True))
    if not result["all_assertions_pass"]: raise SystemExit("NCA-2.0x evaluation failed")
if __name__=="__main__": main()
