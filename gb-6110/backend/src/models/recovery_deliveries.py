from sqlalchemy import JSON, BigInteger, Column, Integer, String, Table
from .base import metadata


# 备份来件登记。以 delivery_code 为幂等键，中断重试同一来件不重复入库。
recovery_deliveries = Table(
    "recovery_deliveries", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("delivery_code", String(64), unique=True, nullable=False),
    Column("site_code", String(24), nullable=False, index=True),
    Column("batch_no", String(48), nullable=True),
    Column("carriers", JSON, nullable=False),
    Column("actor", String(48), nullable=False),
    Column("created_at", BigInteger, nullable=False),
)
