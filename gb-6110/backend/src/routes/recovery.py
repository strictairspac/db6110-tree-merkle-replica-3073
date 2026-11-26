from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response

from src.config.resources import engine
from src.controllers.access import identity, operator, reviewer
from src.controllers.recovery import create_site, ingest_delivery, settle_conflict
from src.schemas.recovery_deliveries import DeliveryInput, DeliveryResult
from src.schemas.recovery_entries import BatchEntry, ConflictEntry, MaterialEntry
from src.schemas.recovery_sites import SiteEntry, SiteInput
from src.services import recovery
from src.utils.serial import canonical_json

router = APIRouter(prefix="/recovery", tags=["Recovery"])


@router.get("/sites", response_model=list[SiteEntry], dependencies=[Depends(identity)])
def sites():
    with engine.connect() as db:
        return recovery.list_sites(db)


@router.post("/sites", response_model=SiteEntry, status_code=201)
def register_site(form: SiteInput, user=Depends(operator)):
    return create_site(form, user)


@router.post("/deliveries", response_model=DeliveryResult, status_code=202)
def receive_delivery(form: DeliveryInput, user=Depends(operator)):
    return ingest_delivery(form, user)


@router.get("/batches", response_model=list[BatchEntry], dependencies=[Depends(identity)])
def batches(site_code: str | None = Query(default=None), status: str | None = Query(default=None)):
    with engine.connect() as db:
        return recovery.list_batches(db, site_code, status)


@router.get("/materials", response_model=list[MaterialEntry], dependencies=[Depends(identity)])
def materials(site_code: str | None = Query(default=None)):
    with engine.connect() as db:
        return recovery.list_materials(db, site_code)


@router.get("/conflicts", response_model=list[ConflictEntry], dependencies=[Depends(identity)])
def conflicts(site_code: str | None = Query(default=None), state: str | None = Query(default=None)):
    with engine.connect() as db:
        return recovery.list_conflicts(db, site_code, state)


@router.post("/conflicts/{conflict_id}/resolve", response_model=ConflictEntry)
def resolve(conflict_id: int, user=Depends(reviewer)):
    return settle_conflict(conflict_id, user)


@router.get("/sites/{site_code}/batches/{batch_no}/evidence", dependencies=[Depends(identity)])
def evidence(site_code: str, batch_no: str):
    with engine.connect() as db:
        bundle = recovery.batch_evidence(db, site_code, batch_no)
    filename = f"recovery-{site_code}-{batch_no}.json"
    return Response(canonical_json(bundle), media_type="application/json", headers={
        "Content-Disposition": f"attachment; filename={filename}",
    })
