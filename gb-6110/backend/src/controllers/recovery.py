from src.config.resources import engine
from src.services import recovery


def create_site(data, user):
    with engine.begin() as db:
        return recovery.upsert_site(db, data, user["username"])


def ingest_delivery(data, user):
    with engine.begin() as db:
        return recovery.ingest(db, data, user["username"])


def settle_conflict(conflict_id, user):
    with engine.begin() as db:
        return recovery.resolve_conflict(db, conflict_id, user["username"])
