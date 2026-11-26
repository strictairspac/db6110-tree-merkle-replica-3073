from typing import Any

from pydantic import BaseModel


class MaterialEntry(BaseModel):
    id: int
    site_code: str
    material_code: str
    batch_no: str | None
    title: str
    payload: dict[str, Any]
    digest: str
    source_delivery: str
    created_by: str


class BatchEntry(BaseModel):
    id: int
    site_code: str
    batch_no: str
    status: str
    material_code: str | None
    result_payload: dict[str, Any] | None
    result_digest: str | None
    signoff_payload: dict[str, Any] | None
    signoff_state: str | None
    source_delivery: str
    actor: str
    created_at: int
    updated_at: int


class ConflictEntry(BaseModel):
    id: int
    site_code: str
    batch_no: str
    kind: str
    state: str
    source_delivery: str
    detail: str
    actor: str
    created_at: int
    resolved_at: int | None
    resolved_by: str | None
