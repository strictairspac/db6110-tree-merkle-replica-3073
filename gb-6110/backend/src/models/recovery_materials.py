from sqlalchemy import JSON, Column, Integer, String, Table, UniqueConstraint
from .base import metadata


# 站点原始资料。每个站点同一资料编号只保留一条；内容冲突时不覆盖。
recovery_materials = Table(
    "recovery_materials", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("site_code", String(24), nullable=False, index=True),
    Column("material_code", String(48), nullable=False),
    Column("batch_no", String(48), nullable=True, index=True),
    Column("title", String(120), nullable=False),
    Column("payload", JSON, nullable=False),
    Column("digest", String(64), nullable=False),
    Column("source_delivery", String(64), nullable=False),
    Column("created_by", String(48), nullable=False),
    UniqueConstraint("site_code", "material_code", name="uq_recovery_material_natural"),
)
