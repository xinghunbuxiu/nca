"""Compare NCA-1.5d baseline with NCA-1.5e source/freshness policy."""
import json
from pathlib import Path
from nca.context_resolution import EntityTypeEvidence, IdentityEvidence, RoleEvidence, resolve_nominal_copula
from nca.adversarial_context import SourceStatus, resolve_with_policy
CORPUS=Path(__file__).resolve().parents[1]/"data"/"nca_1_5e_adversarial_context.jsonl"
AS_OF="2026-12-01"
def load_corpus():
    rows=[json.loads(x) for x in CORPUS.read_text(encoding="utf-8").splitlines() if x.strip()]
    if len({r["id"] for r in rows})!=len(rows): raise ValueError("duplicate corpus IDs")
    if {r["split"] for r in rows}!={"train","test"}: raise ValueError("corpus must contain train and test")
    return rows
def evaluate(rows):
    details=[]
    for row in rows:
        ev=row["evidence"]; s=row["sentence"]
        types=[EntityTypeEvidence(*x) for x in ev["entity_types"]]
        ids=[IdentityEvidence(*x) for x in ev["identities"]]
        roles=[RoleEvidence(*x) for x in ev["roles"]]
        sources=[SourceStatus(**x) for x in row["sources"]]
        base=resolve_nominal_copula(s["subject"],s["predicate"],types,ids,roles)
        cand=resolve_with_policy(s["subject"],s["predicate"],types,ids,roles,sources,AS_OF)
        def ok(x): return x.status==row["gold_status"] and x.relation==row["gold_relation"]
        details.append({"id":row["id"],"split":row["split"],"case":row["case"],"gold_status":row["gold_status"],
            "baseline_status":base.status,"candidate_status":cand.status,"baseline_relation":base.relation,
            "candidate_relation":cand.relation,"candidate_sources":list(cand.evidence),
            "baseline_correct":ok(base),"candidate_correct":ok(cand)})
    def summary(which,split=None):
        ds=[d for d in details if split is None or d["split"]==split]
        return {"total":len(ds),"correct":sum(d[which+"_correct"] for d in ds),
            "accuracy":sum(d[which+"_correct"] for d in ds)/len(ds) if ds else 0,
            "false_resolutions":sum(d[which+"_status"]=="RESOLVED" and not d[which+"_correct"] for d in ds),
            "abstentions":sum(d[which+"_status"]=="NEEDS_CONTEXT" for d in ds),
            "conflicts":sum(d[which+"_status"]=="CONFLICT" for d in ds)}
    return {"milestone":"NCA-1.5e","as_of":AS_OF,"corpus_size":len(rows),
        "train_size":sum(r["split"]=="train" for r in rows),"test_size":sum(r["split"]=="test" for r in rows),
        "baseline":summary("baseline"),"candidate":summary("candidate"),
        "by_split":{"train":{"baseline":summary("baseline","train"),"candidate":summary("candidate","train")},
                    "test":{"baseline":summary("baseline","test"),"candidate":summary("candidate","test")}},
        "details":details,"limitations":["Small authored adversarial mechanism corpus, not a representative language benchmark.",
        "The source registry is caller-supplied; the code does not authenticate publishers or prove claims true.",
        "valid_until is a coarse explicit date cutoff, not temporal reasoning or automatic fact invalidation.",
        "Entity matching remains exact-string matching; no alias discovery or fuzzy entity resolution.",
        "No fact-memory integration or general intelligence claim."]}
def main(): print(json.dumps(evaluate(load_corpus()),ensure_ascii=False,indent=2))
if __name__=="__main__": main()
