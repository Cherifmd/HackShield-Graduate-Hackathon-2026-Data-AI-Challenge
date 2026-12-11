from datetime import date as Date
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Incident(BaseModel):
    date: Date | None = None
    type: str | None = None
    description: str = Field(default='',max_length=10000)
    estimated_amount_eur: Decimal | None = Field(default=None,ge=0,le=10000000)
    vehicle: str | None = None
    zone: str | None = None
    location: str | None = None


class Claim(BaseModel):
    claim_id: str = Field(pattern=r'^[A-Za-z0-9-]{1,80}$')
    domain: Literal['auto'] = 'auto'
    policy_id: str | None = None
    incident: Incident
    estimated_amount_eur: Decimal | None = Field(default=None,ge=0,le=10000000)
    attachments: list[str | dict[str,str]] = Field(default_factory=list,max_length=12)
    policy: dict[str,Any] | None = None
    declared_at: str | None = None
    reported_by: str | None = None


class Policy(BaseModel):
    policy_id: str
    coverage: list[str] | str
    deductible_eur: Decimal = Field(ge=0,le=10000000)
    effective_from: Date | None = None
    effective_to: Date | None = None
    product: str | None = None
    contract_id: str | None = None
    contract_version: str | None = Field(default=None,pattern=r'^[a-f0-9]{64}$')

    @model_validator(mode='after')
    def dates(self):
        if self.effective_from and self.effective_to and self.effective_to<self.effective_from:
            raise ValueError('Policy dates reversed')
        return self


class Evidence(BaseModel):
    evidence_id: str = Field(pattern=r'^ev-[a-z0-9-]+$')
    source_type: Literal['form','image','pdf','audio','contract']
    source_ref: str = Field(min_length=1)
    claim: str
    confidence: float = Field(ge=0,le=1)
    attributes: dict[str,Any] = Field(default_factory=dict)


class Fraud(BaseModel):
    score: float = Field(ge=0,le=1)
    signals: list[str]
    available: bool
    signal_evidence: dict[str,list[str]] = Field(default_factory=dict)


class Consistency(BaseModel):
    status: Literal['consistent','ambiguous','inconsistent']
    issues: list[str]


class Snapshot(BaseModel):
    model_config = ConfigDict(extra='forbid')
    claim_id: str
    domain: Literal['auto'] = 'auto'
    evidences: list[Evidence]
    fraud: Fraud
    consistency: Consistency
    version: str = '1.0.0'
    run_id: str

    @model_validator(mode='after')
    def unique(self):
        ids=[e.evidence_id for e in self.evidences]
        if len(ids)!=len(set(ids)):
            raise ValueError('Duplicate evidence_id')
        for refs in self.fraud.signal_evidence.values():
            if any(r not in ids for r in refs):
                raise ValueError('Invalid signal citation')
        return self
