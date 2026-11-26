import json
from sqlalchemy import func, select
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from migrations.v001_workbench import upgrade
from src.config.resources import engine
from src.config.settings import DEMO_PASSWORD
from src.constants.roles import Role
from src.domain.recovery_fixtures import DELIVERIES as RECOVERY_DELIVERIES
from src.domain.recovery_fixtures import SITES as RECOVERY_SITES
from src.domain.scenario import FIXTURES
from src.models.cases import cases
from src.models.recovery_deliveries import recovery_deliveries
from src.models.recovery_sites import recovery_sites
from src.models.users import users
from src.schemas.recovery_deliveries import DeliveryInput
from src.services import recovery
from src.utils.passwords import hash_password


def insert_new(db, table, key, values):
    if db.dialect.name == "postgresql":
        stmt = pg_insert(table).values(**values).on_conflict_do_nothing(index_elements=[key])
    elif db.dialect.name == "sqlite":
        stmt = sqlite_insert(table).values(**values).on_conflict_do_nothing(index_elements=[key])
    else:
        stmt = mysql_insert(table).values(**values).on_duplicate_key_update(**{key: table.c[key]})
    db.execute(stmt)


def setup_schema():
    with engine.begin() as db:
        upgrade(db)


def seed_recovery(db):
    for site in RECOVERY_SITES:
        insert_new(db, recovery_sites, "site_code", {**site, "created_by": "seed"})
    for delivery_code, site_code, batch_no, material_code, material, result, signoff in RECOVERY_DELIVERIES:
        if db.execute(select(recovery_deliveries.c.delivery_code).where(
                recovery_deliveries.c.delivery_code == delivery_code)).scalar() is not None:
            continue
        form = DeliveryInput(
            delivery_code=delivery_code, site_code=site_code, batch_no=batch_no,
            material_code=material_code, material=material, result=result, signoff=signoff,
        )
        recovery.ingest(db, form, "seed")


def seed():
    with engine.begin() as db:
        existing = set(db.execute(select(users.c.username)).scalars())
        for role in Role:
            if role.value not in existing:
                insert_new(db, users, "username", {
                    "username": role.value, "role": role.value, "password_hash": hash_password(DEMO_PASSWORD),
                })
        for fixture in FIXTURES:
            insert_new(db, cases, "code", {**fixture, "created_by": "seed"})
        seed_recovery(db)
        return {table.name: db.scalar(select(func.count()).select_from(table)) for table in (users, cases)}


if __name__ == "__main__":
    setup_schema()
    print(json.dumps(seed(), sort_keys=True))
