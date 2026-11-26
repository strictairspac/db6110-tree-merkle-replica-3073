from src.models import (  # Register the tables.
    audit,
    cases,
    recovery_batches,
    recovery_conflicts,
    recovery_deliveries,
    recovery_materials,
    recovery_sites,
    reviews,
    runs,
    users,
)
from src.models.base import metadata


def upgrade(connection):
    # Version 1 is additive and fully declarative.
    metadata.create_all(connection)
