from typing import Any

from pydantic import BaseModel, Field, field_validator

from src.utils.serial import canonical_json


class DeliveryInput(BaseModel):
    """一次备份来件。三类载体至少带一个，可只带签核（后到的签核）。"""
    delivery_code: str = Field(min_length=1, max_length=64)
    site_code: str = Field(min_length=1, max_length=24)
    batch_no: str | None = Field(default=None, max_length=48)
    material_code: str | None = Field(default=None, max_length=48)
    material_title: str | None = Field(default=None, max_length=120)
    material: dict[str, Any] | None = None
    result: dict[str, Any] | None = None
    signoff: dict[str, Any] | None = None

    @field_validator("delivery_code", "site_code", "batch_no", "material_code", "material_title")
    @classmethod
    def strip_text(cls, value):
        if value is None:
            return None
        value = value.strip()
        return value or None

    @field_validator("material", "result", "signoff")
    @classmethod
    def check_size(cls, value):
        if value is not None and len(canonical_json(value)) > 400_000:
            raise ValueError("单个载体不能超过 400 KB")
        return value


class DeliveryResult(BaseModel):
    delivery_code: str
    site_code: str
    batch_no: str | None
    carriers: list[str]
    duplicate: bool
    effects: dict[str, Any]
