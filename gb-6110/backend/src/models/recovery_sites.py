from sqlalchemy import Column, Integer, String, Table
from .base import metadata


# 站点（原站）。同号的资料、批次、签核以 site_code 归原站隔离。
recovery_sites = Table(
    "recovery_sites", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("site_code", String(24), unique=True, nullable=False),
    Column("name", String(120), nullable=False),
    Column("created_by", String(48), nullable=False),
)
