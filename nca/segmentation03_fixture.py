"""SEGMENTATION-03 fixture: candidate inventory is distinct from occurrence segmentation."""
from __future__ import annotations
from dataclasses import dataclass
import hashlib
import json
from typing import Mapping, Sequence
from nca.segmentation02_fixture import (
    PublicDataset, PublicObservation, generate_segmentation02_fixture,
)


@dataclass(frozen=True)
class _Gold03:
    observation_id: str
    target_spans: tuple[tuple[int,int],...]
    family_id: str
    split: str
    text_length: int
    unknown_case: bool


class HiddenSegmentation03Evaluator:
    def __init__(self, records: Sequence[_Gold03]):
        if not records: raise ValueError("evaluator requires records")
        ids=[r.observation_id for r in records]
        if len(ids)!=len(set(ids)): raise ValueError("duplicate evaluator IDs")
        if any(r.split not in {"train","validation","final_heldout"} for r in records):
            raise ValueError("invalid split")
        self.__records=tuple(records)

    def evaluate_candidates(self, split: str, candidate_surfaces: Sequence[str]) -> dict:
        if split!="validation":
            raise ValueError("this stage permits validation inventory scoring only")
        if not isinstance(candidate_surfaces,(list,tuple)):
            raise ValueError("candidate_surfaces must be a sequence")
        if any(not isinstance(x,str) or not x for x in candidate_surfaces):
            raise ValueError("candidate surfaces must be non-empty strings")
        candidates=set(candidate_surfaces)
        rows=[r for r in self.__records if r.split==split]
        gold={
            next(row.text[a:b] for data in (self.__public_validation,) for row in data.observations
                 if row.observation_id==record.observation_id)
            for record in rows for a,b in record.target_spans
        }
        tp=len(candidates & gold)
        precision=tp/len(candidates) if candidates else 0.0
        recall=tp/len(gold) if gold else 0.0
        f1=2*precision*recall/(precision+recall) if precision+recall else 0.0
        return {
            "metric":"segmentation03_candidate_inventory_v1","split":split,
            "candidate_type_count":len(candidates),"gold_expression_type_count":len(gold),
            "candidate_type_tp":tp,"candidate_type_fp":len(candidates)-tp,
            "candidate_type_fn":len(gold)-tp,
            "candidate_type_precision":precision,"candidate_type_recall":recall,
            "candidate_type_f1":f1,"gold_labels_disclosed":0,
        }

    def bind_public_validation(self, dataset: PublicDataset) -> None:
        self.__public_validation=dataset


@dataclass(frozen=True)
class Segmentation03Fixture:
    training: PublicDataset
    validation: PublicDataset
    final_heldout: PublicDataset
    evaluator: HiddenSegmentation03Evaluator


def _new_id(seed:int, split:str, label:str)->str:
    raw=f"{seed}|{split}|{label}|nca-seg03".encode()
    return "s03-"+hashlib.sha256(raw).hexdigest()[:24]


def generate_segmentation03_fixture(seed:int=20261207)->Segmentation03Fixture:
    base=generate_segmentation02_fixture(seed)
    datasets={
        "train":list(base.training.observations),
        "validation":list(base.validation.observations),
        "final_heldout":list(base.final_heldout.observations),
    }
    base_records=base.evaluator._HiddenSegmentation02Evaluator__records
    gold=[_Gold03(r.observation_id,r.target_spans,r.family_id,r.split,
                  r.text_length,r.unknown_case) for r in base_records]
    contexts={
        "train":("训练新语境","材料待复核"),
        "validation":("验证新语境","材料待分析"),
        "final_heldout":("最终新语境","材料待验证"),
    }
    for split,(left,right) in contexts.items():
        # The same surface "山海风" is a target expression in one occurrence,
        # and a cross-boundary substring in another occurrence (山海 + 风铃).
        single_text=left+"山海风"+right
        single_start=len(left)
        single_id=_new_id(seed,split,"ambiguous-single")
        datasets[split].append(PublicObservation(single_id,single_text))
        gold.append(_Gold03(single_id,((single_start,single_start+3),),
                            f"ambiguous-{split}-single",split,len(single_text),False))

        split_text=left+"山海"+"风铃"+right
        split_start=len(left)
        split_id=_new_id(seed,split,"ambiguous-cross-boundary")
        datasets[split].append(PublicObservation(split_id,split_text))
        gold.append(_Gold03(split_id,((split_start,split_start+2),
                                      (split_start+2,split_start+4)),
                            f"ambiguous-{split}-cross",split,len(split_text),False))
    evaluator=HiddenSegmentation03Evaluator(gold)
    validation=PublicDataset(1,tuple(datasets["validation"]))
    evaluator.bind_public_validation(validation)
    return Segmentation03Fixture(
        PublicDataset(1,tuple(datasets["train"])),validation,
        PublicDataset(1,tuple(datasets["final_heldout"])),evaluator,
    )


def audit_segmentation03_fixture(fixture:Segmentation03Fixture)->dict:
    parts={"train":fixture.training,"validation":fixture.validation,
           "final_heldout":fixture.final_heldout}
    ids={k:{r.observation_id for r in v.observations} for k,v in parts.items()}
    records=fixture.evaluator._HiddenSegmentation03Evaluator__records
    families={k:{r.family_id for r in records if r.split==k} for k in parts}
    id_overlap=sum(len(ids[a]&ids[b]) for a,b in (
        ("train","validation"),("train","final_heldout"),("validation","final_heldout")))
    family_overlap=sum(len(families[a]&families[b]) for a,b in (
        ("train","validation"),("train","final_heldout"),("validation","final_heldout")))
    for name,data in parts.items():
        for row in data.observations:
            if set(row.to_dict())!={"observation_id","text"}:
                raise ValueError("unexpected public fields")
            if not row.observation_id.startswith("s02-") and not row.observation_id.startswith("s03-"):
                raise ValueError("invalid opaque ID")
    if id_overlap or family_overlap: raise ValueError("split overlap")
    # Confirm same raw substring has distinct hidden roles in validation.
    validation_gold=[r for r in records if r.split=="validation"]
    single=next(r for r in validation_gold if r.family_id.endswith("ambiguous-single"))
    cross=next(r for r in validation_gold if r.family_id.endswith("ambiguous-cross"))
    single_text=next(o.text for o in fixture.validation.observations if o.observation_id==single.observation_id)
    cross_text=next(o.text for o in fixture.validation.observations if o.observation_id==cross.observation_id)
    single_surface=single_text[single.target_spans[0][0]:single.target_spans[0][1]]
    cross_surface=cross_text[len("验证新语境"):len("验证新语境")+3]
    return {
        "observation_counts":{k:len(v.observations) for k,v in parts.items()},
        "observation_id_overlap":id_overlap,"context_family_overlap":family_overlap,
        "public_fields_allowlisted":True,"split_integrity":True,
        "ambiguous_surface":single_surface,
        "surface_is_target_in_single_case":single_surface=="山海风",
        "same_surface_crosses_gold_boundary_in_other_case":cross_surface=="山海风",
    }
