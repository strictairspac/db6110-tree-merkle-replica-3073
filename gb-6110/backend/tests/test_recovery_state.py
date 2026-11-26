"""领域状态机：待补、恢复、后到签核、冲突留核、幂等重试。"""
from sqlalchemy import select

from tests._harness import Checker, build_harness
from src.domain import recovery as domain
from src.models.recovery_batches import recovery_batches
from src.models.recovery_conflicts import recovery_conflicts
from src.models.recovery_deliveries import recovery_deliveries
from src.schemas.recovery_deliveries import DeliveryInput
from src.schemas.recovery_sites import SiteInput
from src.services import recovery as svc

engine = None


def ingest(**kw):
    with engine.begin() as db:
        return svc.ingest(db, DeliveryInput(**kw), "tester")


def batch(site, no):
    with engine.connect() as db:
        return dict(db.execute(select(recovery_batches).where(
            recovery_batches.c.site_code == site,
            recovery_batches.c.batch_no == no)).mappings().one())


def main():
    global engine
    engine = build_harness()  # 执行期建独立库，避免导入期与其他测试互相覆盖引擎引用。
    check = Checker()
    with engine.begin() as db:
        svc.upsert_site(db, SiteInput(site_code="TS-01", name="西河原站"), "tester")
        svc.upsert_site(db, SiteInput(site_code="TS-02", name="东城原站"), "tester")

    ingest(delivery_code="S-001", site_code="TS-01", batch_no="B-100",
           result={"summary": "西河晨班", "tag": "r1"})
    b = batch("TS-01", "B-100")
    check.check("缺资料批次标记待补", b["status"] == domain.PENDING, b["status"])
    check.check("待补批次已存原结果", b["result_payload"] is not None)

    ingest(delivery_code="S-002", site_code="TS-02", batch_no="B-100", material_code="M-100",
           material={"street": "东砖街", "trees": 6},
           result={"summary": "东城一致", "tag": "r2"},
           signoff={"reviewer": "r", "note": "东城签核", "signed_at": "2026-11-20T09:10+08:00"})
    check.check("同号批次各归原站-ST02已恢复", batch("TS-02", "B-100")["status"] == domain.RESTORED)
    check.check("同号批次各归原站-ST01仍待补", batch("TS-01", "B-100")["status"] == domain.PENDING)
    check.check("ST02 随包签核已挂", batch("TS-02", "B-100")["signoff_state"] == domain.BOUND)

    ingest(delivery_code="S-003", site_code="TS-01", batch_no="B-100", material_code="M-100",
           material={"street": "槐河路", "trees": 48})
    b = batch("TS-01", "B-100")
    check.check("补料后待补转已恢复", b["status"] == domain.RESTORED, b["status"])
    check.check("批次挂上资料编号", b["material_code"] == "M-100")
    check.check("原结果保留可查", b["result_payload"]["tag"] == "r1")
    with engine.connect() as db:
        bundle = svc.batch_evidence(db, "TS-01", "B-100")
    check.check("证据含资料+批次", bundle["material"] is not None)

    ingest(delivery_code="S-004", site_code="TS-01", batch_no="B-100",
           signoff={"reviewer": "r", "note": "西河签核后到", "signed_at": "2026-11-21T15:30+08:00"})
    b = batch("TS-01", "B-100")
    check.check("后到签核补绑不丢", b["signoff_payload"]["note"] == "西河签核后到")
    check.check("补签后批次仍已恢复", b["status"] == domain.RESTORED)

    ingest(delivery_code="S-005", site_code="TS-01", batch_no="B-200", material_code="M-200",
           material={"street": "栖霞巷"}, result={"summary": "栖霞巷", "tag": "r3"},
           signoff={"reviewer": "r", "note": "B-200已签", "signed_at": "2026-11-22T10:00+08:00"})
    check.check("已签备份直接恢复", batch("TS-01", "B-200")["status"] == domain.RESTORED)

    ingest(delivery_code="S-006", site_code="TS-01", batch_no="B-200",
           result={"summary": "早期版本", "tag": "r3-old"})
    b200 = batch("TS-01", "B-200")
    with engine.connect() as db:
        conflicts = svc.list_conflicts(db, "TS-01", domain.HOLD)
    check.check("结果冲突留待核对", b200["status"] == domain.CONFLICT, b200["status"])
    check.check("冲突已结果不被覆盖", b200["result_payload"]["tag"] == "r3")
    check.check("产生一条待核对记录", len(conflicts) == 1
                and conflicts[0]["kind"] == domain.RESULT_CONFLICT)

    with engine.connect() as db:
        n_delivery = len(db.execute(select(recovery_deliveries)).all())
        n_batch = len(db.execute(select(recovery_batches)).all())
    dup = ingest(delivery_code="S-001", site_code="TS-01", batch_no="B-100",
                 result={"summary": "西河晨班", "tag": "r1"})
    with engine.connect() as db:
        check.check("重复来件幂等跳过", dup["duplicate"] is True)
        check.check("重试不重复入库(来件)", len(db.execute(select(recovery_deliveries)).all()) == n_delivery)
        check.check("重试不重复入库(批次)", len(db.execute(select(recovery_batches)).all()) == n_batch)

    ingest(delivery_code="S-007", site_code="TS-01", batch_no="B-200",
           result={"summary": "早期版本", "tag": "r3-old"})
    with engine.connect() as db:
        check.check("同类冲突不重复登记",
                    len(svc.list_conflicts(db, "TS-01", domain.HOLD)) == 1)

    with engine.begin() as db:
        cid = db.execute(select(recovery_conflicts.c.id)).scalar()
        resolved = svc.resolve_conflict(db, cid, "reviewer")
    check.check("冲突可标记已核对", resolved["state"] == domain.RESOLVED)
    check.check("核对后批次恢复可查", batch("TS-01", "B-200")["status"] == domain.RESTORED)

    ingest(delivery_code="S-008", site_code="TS-01", batch_no="B-300", material_code="M-300",
           material={"street": "首版"})
    ingest(delivery_code="S-009", site_code="TS-01", batch_no="B-300", material_code="M-300",
           material={"street": "冲突版"})
    with engine.connect() as db:
        m300 = [m for m in svc.list_materials(db, "TS-01") if m["material_code"] == "M-300"]
        mat_conflicts = [c for c in svc.list_conflicts(db, "TS-01", domain.HOLD)
                         if c["kind"] == domain.MATERIAL_CONFLICT]
    check.check("资料冲突不覆盖原件", len(m300) == 1 and m300[0]["payload"]["street"] == "首版")
    check.check("资料冲突留待核对", len(mat_conflicts) == 1)

    ingest(delivery_code="S-010", site_code="TS-01", batch_no="B-400",
           signoff={"reviewer": "r", "note": "先到签核", "signed_at": "2026-11-23T08:00+08:00"})
    b400 = batch("TS-01", "B-400")
    check.check("先到签核暂挂且批次待补",
                b400["signoff_state"] == domain.BOUND and b400["status"] == domain.PENDING)

    # 资料先到、批次结果后到：结果送达时按站点+批次号回查到资料，直接恢复。
    ingest(delivery_code="S-011", site_code="TS-01", batch_no="B-500", material_code="M-500",
           material={"street": "资料先到"})
    with engine.connect() as db:
        check.check("资料先到时尚无批次",
                    all(b["batch_no"] != "B-500" for b in svc.list_batches(db)))
    ingest(delivery_code="S-012", site_code="TS-01", batch_no="B-500",
           result={"summary": "结果后到", "tag": "r5"})
    b500 = batch("TS-01", "B-500")
    check.check("结果后到自动回查资料并恢复", b500["status"] == domain.RESTORED, b500["status"])
    check.check("回查后批次挂上资料编号", b500["material_code"] == "M-500")
    with engine.connect() as db:
        bundle = svc.batch_evidence(db, "TS-01", "B-500")
    check.check("证据回查到先到资料", bundle["material"] is not None
                and bundle["material"]["payload"]["street"] == "资料先到")

    from fastapi import HTTPException
    for kw, label in [
        (dict(delivery_code="S-900", site_code="TS-01"), "空载体被拒绝"),
        (dict(delivery_code="S-901", site_code="GHOST", batch_no="B-9", result={"x": 1}),
         "未知站点被拒绝"),
    ]:
        try:
            ingest(**kw)
            check.check(label, False)
        except HTTPException as exc:
            check.check(label, exc.status_code in (404, 422))
    check.summary()


if __name__ == "__main__":
    main()
