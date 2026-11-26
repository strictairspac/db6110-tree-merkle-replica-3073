from time import time

from fastapi import HTTPException
from sqlalchemy import insert, select, update
from sqlalchemy.exc import IntegrityError

from src.domain import recovery as domain
from src.models.recovery_batches import recovery_batches
from src.models.recovery_conflicts import recovery_conflicts
from src.models.recovery_deliveries import recovery_deliveries
from src.models.recovery_materials import recovery_materials
from src.models.recovery_sites import recovery_sites
from .audit import record


def upsert_site(db, data, actor):
    existing = db.execute(
        select(recovery_sites).where(recovery_sites.c.site_code == data.site_code)
    ).mappings().first()
    if existing:
        return dict(existing)
    try:
        result = db.execute(insert(recovery_sites).values(
            site_code=data.site_code, name=data.name, created_by=actor))
    except IntegrityError as exc:
        raise HTTPException(409, "站点编号已存在") from exc
    record(db, "recovery_site", actor, "recovery_site", result.inserted_primary_key[0])
    return dict(db.execute(select(recovery_sites).where(
        recovery_sites.c.site_code == data.site_code)).mappings().first())


def list_sites(db):
    return [dict(row) for row in db.execute(
        select(recovery_sites).order_by(recovery_sites.c.id)).mappings()]


def _get_site(db, site_code):
    site = db.execute(select(recovery_sites).where(
        recovery_sites.c.site_code == site_code)).mappings().first()
    if site is None:
        raise HTTPException(404, f"站点 {site_code} 不存在，请先登记站点")
    return dict(site)


def _get_material(db, site_code, material_code):
    return db.execute(select(recovery_materials).where(
        recovery_materials.c.site_code == site_code,
        recovery_materials.c.material_code == material_code,
    )).mappings().first()


def _material_for_batch(db, site_code, batch_no, material_code):
    """恢复批次回查原资料：优先资料编号，其次按站点+批次号关联（资料先到场景）。"""
    if material_code:
        found = _get_material(db, site_code, material_code)
        if found is not None:
            return found
    if batch_no:
        return db.execute(select(recovery_materials).where(
            recovery_materials.c.site_code == site_code,
            recovery_materials.c.batch_no == batch_no,
        )).mappings().first()
    return None


def _get_batch(db, site_code, batch_no):
    return db.execute(select(recovery_batches).where(
        recovery_batches.c.site_code == site_code,
        recovery_batches.c.batch_no == batch_no,
    )).mappings().first()


def _open_conflict(db, site_code, batch_no, kind):
    return db.execute(select(recovery_conflicts).where(
        recovery_conflicts.c.site_code == site_code,
        recovery_conflicts.c.batch_no == batch_no,
        recovery_conflicts.c.kind == kind,
        recovery_conflicts.c.state == domain.HOLD,
    )).mappings().first()


def _log_conflict(db, site_code, batch_no, kind, delivery_code, detail, actor):
    # 同类未决冲突只留一条，重复来件不刷新增量。
    if _open_conflict(db, site_code, batch_no, kind) is not None:
        return
    result = db.execute(insert(recovery_conflicts).values(
        site_code=site_code, batch_no=batch_no, kind=kind, state=domain.HOLD,
        source_delivery=delivery_code, detail=detail[:500], actor=actor, created_at=int(time())))
    record(db, "recovery_conflict", actor, "recovery_conflict", result.inserted_primary_key[0])


def _reevaluate(db, batch):
    """按当前资料、结果与未决冲突重算批次状态，并在资料补齐时挂上资料编号。"""
    site_code, batch_no = batch["site_code"], batch["batch_no"]
    open_conflicts = db.execute(select(recovery_conflicts).where(
        recovery_conflicts.c.site_code == site_code,
        recovery_conflicts.c.batch_no == batch_no,
        recovery_conflicts.c.state == domain.HOLD,
    )).mappings().all()
    material = _material_for_batch(db, site_code, batch_no, batch["material_code"])
    material_ready = material is not None and batch["result_payload"] is not None
    new_status = domain.classify_batch(material_ready, bool(open_conflicts))
    values = {"status": new_status, "updated_at": int(time())}
    if material is not None and not batch["material_code"]:
        values["material_code"] = material["material_code"]
    db.execute(update(recovery_batches).where(
        recovery_batches.c.id == batch["id"]).values(**values))
    return new_status


def _ensure_batch(db, site_code, batch_no, delivery_code, actor, now):
    batch = _get_batch(db, site_code, batch_no)
    if batch is not None:
        return dict(batch), False
    values = {
        "site_code": site_code, "batch_no": batch_no, "status": domain.PENDING,
        "material_code": None, "result_payload": None, "result_digest": None,
        "signoff_payload": None, "signoff_state": None,
        "source_delivery": delivery_code, "actor": actor,
        "created_at": now, "updated_at": now,
    }
    try:
        result = db.execute(insert(recovery_batches).values(**values))
        batch_id = result.inserted_primary_key[0]
    except IntegrityError:
        # 并发下自然键已建，取回既有批次即可，不重复入库。
        return dict(_get_batch(db, site_code, batch_no)), False
    record(db, "recovery_batch", actor, "recovery_batch", batch_id)
    values["id"] = batch_id
    return values, True


def ingest(db, data, actor):
    """处理一次备份来件。整个过程在一个事务内，按 delivery_code 幂等。"""
    try:
        payload = domain.validate_delivery(data.model_dump())
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    site_code = payload["site_code"]
    delivery_code = payload["delivery_code"]
    batch_no = payload["batch_no"]
    now = int(time())

    # 中断重试：同一来件已登记则原样返回，不重复入库。
    existing = db.execute(select(recovery_deliveries).where(
        recovery_deliveries.c.delivery_code == delivery_code)).mappings().first()
    if existing is not None:
        return {"delivery_code": delivery_code, "site_code": site_code, "batch_no": batch_no,
                "carriers": existing["carriers"], "duplicate": True,
                "effects": {"note": "来件已处理，幂等跳过"}}

    _get_site(db, site_code)
    carriers = []
    effects = {}
    batch = None

    # 1) 资料载体
    material_effect = None
    material_code = None
    if payload["material"] is not None:
        carriers.append(domain.MATERIAL)
        material_code = (data.material_code or batch_no or "").strip() or None
        if not material_code:
            raise HTTPException(422, "携带资料时须提供 material_code 或 batch_no")
        title = (data.material_title or material_code).strip()
        material_payload = payload["material"]
        digest = domain.digest_of(material_payload)
        found = _get_material(db, site_code, material_code)
        if found is None:
            db.execute(insert(recovery_materials).values(
                site_code=site_code, material_code=material_code, batch_no=batch_no,
                title=title, payload=material_payload, digest=digest,
                source_delivery=delivery_code, created_by=actor))
            material_effect = "inserted"
            effects["material"] = "inserted"
        elif domain.same_payload(found["payload"], material_payload):
            material_effect = "unchanged"
            effects["material"] = "unchanged"
        else:
            _log_conflict(db, site_code, batch_no or material_code, domain.MATERIAL_CONFLICT,
                          delivery_code, f"资料 {material_code} 来件内容与已入库版本不一致", actor)
            material_effect = "conflict"
            effects["material"] = "conflict"
        # 只带资料的补料包：若同号批次已存在，进入重算，使其由待补转为已恢复。
        if batch_no and batch is None:
            existing_batch = _get_batch(db, site_code, batch_no)
            if existing_batch is not None:
                batch = dict(existing_batch)

    # 2) 批次结果载体（需要 batch_no）
    if payload["result"] is not None:
        carriers.append(domain.RESULT)
        batch, _created = _ensure_batch(db, site_code, batch_no, delivery_code, actor, now)
        result_payload = payload["result"]
        result_digest = domain.digest_of(result_payload)
        if batch["result_payload"] is None:
            db.execute(update(recovery_batches).where(recovery_batches.c.id == batch["id"]).values(
                result_payload=result_payload, result_digest=result_digest, updated_at=now))
            batch["result_payload"] = result_payload
            batch["result_digest"] = result_digest
            effects["result"] = "inserted"
        elif batch["result_digest"] == result_digest:
            effects["result"] = "unchanged"
        else:
            _log_conflict(db, site_code, batch_no, domain.RESULT_CONFLICT, delivery_code,
                          f"批次 {batch_no} 来件结果与已恢复结果摘要不一致，来件留待核对", actor)
            effects["result"] = "conflict"

    # 3) 签核载体（可后到、可只带签核）
    if payload["signoff"] is not None:
        carriers.append(domain.SIGNOFF)
        if batch is None:
            batch, _created = _ensure_batch(db, site_code, batch_no, delivery_code, actor, now)
        if batch["signoff_payload"] is None:
            db.execute(update(recovery_batches).where(recovery_batches.c.id == batch["id"]).values(
                signoff_payload=payload["signoff"], signoff_state=domain.BOUND, updated_at=now))
            batch["signoff_payload"] = payload["signoff"]
            batch["signoff_state"] = domain.BOUND
            effects["signoff"] = "bound"
        elif domain.same_payload(batch["signoff_payload"], payload["signoff"]):
            effects["signoff"] = "unchanged"
        else:
            # 后到且内容不同的签核也留待核对，不覆盖已签备份。
            _log_conflict(db, site_code, batch_no, "signoff_conflict", delivery_code,
                          f"批次 {batch_no} 后到签核与已挂签核不一致", actor)
            effects["signoff"] = "conflict"

    # 4) 资料齐备后联动批次：挂上资料编号并重算状态
    if batch is not None and payload["material"] is not None and material_effect == "inserted":
        if not batch["material_code"]:
            db.execute(update(recovery_batches).where(recovery_batches.c.id == batch["id"]).values(
                material_code=material_code))
            batch["material_code"] = material_code

    if batch is not None:
        refreshed = dict(_get_batch(db, site_code, batch_no))
        status = _reevaluate(db, refreshed)
        effects["batch_status"] = status

    delivery = db.execute(insert(recovery_deliveries).values(
        delivery_code=delivery_code, site_code=site_code, batch_no=batch_no,
        carriers=carriers, actor=actor, created_at=now))
    record(db, "recovery_delivery", actor, "recovery_delivery", delivery.inserted_primary_key[0])

    return {"delivery_code": delivery_code, "site_code": site_code, "batch_no": batch_no,
            "carriers": carriers, "duplicate": False, "effects": effects}


def list_batches(db, site_code=None, status=None):
    query = select(recovery_batches)
    if site_code:
        query = query.where(recovery_batches.c.site_code == site_code)
    if status:
        query = query.where(recovery_batches.c.status == status)
    return [dict(row) for row in db.execute(
        query.order_by(recovery_batches.c.id.desc()).limit(200)).mappings()]


def get_batch(db, site_code, batch_no):
    batch = _get_batch(db, site_code, batch_no)
    if batch is None:
        raise HTTPException(404, "恢复批次不存在")
    return dict(batch)


def list_materials(db, site_code=None):
    query = select(recovery_materials)
    if site_code:
        query = query.where(recovery_materials.c.site_code == site_code)
    return [dict(row) for row in db.execute(
        query.order_by(recovery_materials.c.id.desc()).limit(200)).mappings()]


def list_conflicts(db, site_code=None, state=None):
    query = select(recovery_conflicts)
    if site_code:
        query = query.where(recovery_conflicts.c.site_code == site_code)
    if state:
        query = query.where(recovery_conflicts.c.state == state)
    return [dict(row) for row in db.execute(
        query.order_by(recovery_conflicts.c.id.desc()).limit(200)).mappings()]


def resolve_conflict(db, conflict_id, actor):
    conflict = db.execute(select(recovery_conflicts).where(
        recovery_conflicts.c.id == conflict_id)).mappings().first()
    if conflict is None:
        raise HTTPException(404, "待核对记录不存在")
    if conflict["state"] == domain.RESOLVED:
        return dict(conflict)
    now = int(time())
    db.execute(update(recovery_conflicts).where(recovery_conflicts.c.id == conflict_id).values(
        state=domain.RESOLVED, resolved_at=now, resolved_by=actor))
    record(db, "recovery_resolve", actor, "recovery_conflict", conflict_id)
    batch = _get_batch(db, conflict["site_code"], conflict["batch_no"])
    if batch is not None:
        _reevaluate(db, dict(batch))
    return dict(db.execute(select(recovery_conflicts).where(
        recovery_conflicts.c.id == conflict_id)).mappings().first())


def batch_evidence(db, site_code, batch_no):
    batch = get_batch(db, site_code, batch_no)
    material = _material_for_batch(db, site_code, batch_no, batch["material_code"])
    conflicts = db.execute(select(recovery_conflicts).where(
        recovery_conflicts.c.site_code == site_code,
        recovery_conflicts.c.batch_no == batch_no,
    )).mappings().all()
    return {
        "batch": batch,
        "material": dict(material) if material else None,
        "conflicts": [dict(row) for row in conflicts],
    }
