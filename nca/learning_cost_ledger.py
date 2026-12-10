"""Strict cost accounting for bounded NCA learning operations."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Generic, TypeVar
T=TypeVar("T")
@dataclass(frozen=True)
class CostEntry:
    operation_id:str
    stage:str
    amount:int
    unit:str
    provider_id:str
    provider_version:str
    def validate(self):
        for f in ("operation_id","stage","unit","provider_id","provider_version"):
            v=getattr(self,f)
            if not isinstance(v,str) or not v.strip(): raise ValueError(f"{f} must be non-empty")
        if type(self.amount) is not int or self.amount<0: raise ValueError("cost amount must be a non-negative integer")
@dataclass(frozen=True)
class CostedResult(Generic[T]):
    value:T
    cost:int
    unit:str
    provider_id:str
    provider_version:str
    def validate(self):
        if type(self.cost) is not int or self.cost<0: raise ValueError("cost must be a non-negative integer")
        for f in ("unit","provider_id","provider_version"):
            v=getattr(self,f)
            if not isinstance(v,str) or not v.strip(): raise ValueError(f"{f} must be non-empty")
@dataclass(frozen=True)
class LearningCostLedger:
    unit:str
    budget:int
    entries:tuple[CostEntry,...]=()
    def __post_init__(self):
        if not isinstance(self.unit,str) or not self.unit.strip(): raise ValueError("ledger unit must be non-empty")
        if type(self.budget) is not int or self.budget<0: raise ValueError("budget must be a non-negative integer")
        if not isinstance(self.entries,tuple): raise ValueError("entries must be a tuple")
        ids=set()
        for e in self.entries:
            e.validate()
            if e.unit!=self.unit: raise ValueError("all cost entries must use the ledger unit")
            if e.operation_id in ids: raise ValueError("cost operation IDs must be unique")
            ids.add(e.operation_id)
    @property
    def total(self): return sum(e.amount for e in self.entries)
    @property
    def remaining(self): return self.budget-self.total
    @property
    def exceeded(self): return self.total>self.budget
    def record(self,e):
        e.validate()
        if e.unit!=self.unit: raise ValueError("cost entry unit does not match ledger unit")
        if any(x.operation_id==e.operation_id for x in self.entries): raise ValueError("cost operation IDs must be unique")
        return LearningCostLedger(self.unit,self.budget,self.entries+(e,))
    def record_result(self,*,operation_id,stage,result):
        if not isinstance(result,CostedResult): raise ValueError("stage must return CostedResult")
        result.validate()
        return self.record(CostEntry(operation_id,stage,result.cost,result.unit,result.provider_id,result.provider_version)),result.value
