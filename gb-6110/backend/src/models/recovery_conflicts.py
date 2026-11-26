from sqlalchemy import BigInteger, Column, Integer, String, Table
from .base import metadata


# 同批次结果或资料冲突时，来件留待核对，不覆盖已恢复数据。
recovery_conflicts = Table(
    "recovery_conflicts", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("site_code", String(24), nullable=False, index=True),
    Column("batch_no", String(48), nullable=False, index=True),
    Column("kind", String(24), nullable=False),
    Column("state", String(16), nullable=False, index=True),
    Column("source_delivery", String(64), nullable=False),
    Column("detail", String(500), nullable=False),
    Column("actor", String(48), nullable=False),
    Column("created_at", BigInteger, nullable=False),
    Column("resolved_at", BigInteger, nullable=True),
    Column("resolved_by", String(48), nullable=True),
)
