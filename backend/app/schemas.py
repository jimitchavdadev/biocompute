"""BioCompute schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, Field, field_validator


class UserRegister(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)

    @field_validator("email")
    @classmethod
    def validate_email_format(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValueError("Invalid email address.")
        return cleaned


class UserLogin(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class DatasetOut(BaseModel):
    id: str
    slug: str
    name: str
    organism: str
    assay_type: str
    sha256_hash: str
    sample_count: int
    qc_json: dict[str, Any]
    created_at: datetime
    model_config = {"from_attributes": True}


class RunCreate(BaseModel):
    dataset_id: str = Field(min_length=1, max_length=64)
    pipeline_name: Literal["gc_kmer_profile", "orf_translation", "differential_expression"] = "gc_kmer_profile"
    params: dict[str, Any] = Field(default_factory=dict)


class RunOut(BaseModel):
    id: str
    dataset_id: str
    owner_id: str
    pipeline_name: str
    params_json: dict[str, Any]
    metrics_json: dict[str, Any]
    results_json: dict[str, Any]
    provenance_hash: str
    status: str
    duration_ms: int
    created_at: datetime
    model_config = {"from_attributes": True}


class CompareIn(BaseModel):
    run_ids: list[str] = Field(min_length=2, max_length=4)


class CompareOut(BaseModel):
    runs: list[RunOut]
    metrics_comparison: dict[str, dict[str, Any]]
    provenance_diff: dict[str, Any]
