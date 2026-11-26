from sqlalchemy import JSON, BigInteger, Column, Integer, String, Table, UniqueConstraint
from .base import metadata


# 备份点验恢复批次。自然键 (site_code, batch_no)，同站同号只此一条。
recovery_batches = Table(
    "recovery_batches", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("site_code", String(24), nullable=False, index=True),
    Column("batch_no", String(48), nullable=False),
    Column("status", String(16), nullable=False, index=True),
    Column("material_code", String(48), nullable=True),
    Column("result_payload", JSON(none_as_null=True), nullable=True),
    Column("result_digest", String(64), nullable=True),
    Column("signoff_payload", JSON(none_as_null=True), nullable=True),
    Column("signoff_state", String(16), nullable=True),
    Column("source_delivery", String(64), nullable=False),
    Column("actor", String(48), nullable=False),
    Column("created_at", BigInteger, nullable=False),
    Column("updated_at", BigInteger, nullable=False),
    UniqueConstraint("site_code", "batch_no", name="uq_recovery_batch_natural"),
)
