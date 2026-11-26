"""演示种子：乱序来件序列在全新库上落库，且重复执行幂等。"""
from sqlalchemy import select

from tests._harness import Checker, build_harness
from src.domain import recovery as domain
from src.models.recovery_batches import recovery_batches
from src.models.recovery_conflicts import recovery_conflicts
from src.models.recovery_deliveries import recovery_deliveries
from src.models.recovery_materials import recovery_materials
from src.models.recovery_sites import recovery_sites
import scripts.seed_demo as seed_module

engine = None


def main():
    global engine
    engine = build_harness()  # 执行期建独立库。
    check = Checker()
    # 在执行时重绑，避免其他测试模块导入 src.main 后把 seed_demo.engine 指向别处。
    seed_module.engine = engine
    seed_module.seed()
    seed_module.seed()  # 第二次执行验证幂等

    with engine.connect() as db:
        sites = db.execute(select(recovery_sites)).mappings().all()
        deliveries = db.execute(
            select(recovery_deliveries).order_by(recovery_deliveries.c.id)).mappings().all()
        batches = db.execute(select(recovery_batches)).mappings().all()
        conflicts = db.execute(select(recovery_conflicts)).mappings().all()
        materials = db.execute(select(recovery_materials)).mappings().all()

    codes = [d["delivery_code"] for d in deliveries]
    check.check("种子幂等：站点 2 个", len(sites) == 2, str(len(sites)))
    check.check("重复来件只入库一次", len(codes) == len(set(codes)) == 6, str(codes))

    def find(site, no):
        return next(b for b in batches if b["site_code"] == site and b["batch_no"] == no)

    b100_01 = find("ST-01", "B-100")
    b100_02 = find("ST-02", "B-100")
    b200 = find("ST-01", "B-200")
    check.check("ST-01 B-100 补料后已恢复", b100_01["status"] == domain.RESTORED, b100_01["status"])
    check.check("ST-01 B-100 后到签核已补挂",
                b100_01["signoff_payload"] and
                b100_01["signoff_payload"]["note"].startswith("西河备份签核"))
    check.check("ST-02 B-100 各归原站已恢复", b100_02["status"] == domain.RESTORED)
    check.check("ST-02 B-100 随包签核保留", b100_02["signoff_payload"] is not None)
    check.check("B-200 结果冲突留待核对", b200["status"] == domain.CONFLICT, b200["status"])
    check.check("B-200 原结果未被覆盖", b200["result_payload"]["tag"] == "r3")
    check.check("仅 1 条结果冲突记录",
                len([c for c in conflicts if c.kind == domain.RESULT_CONFLICT]) == 1)
    check.check("资料按站隔离入库",
                {m["site_code"] for m in materials} == {"ST-01", "ST-02"})
    check.summary()


if __name__ == "__main__":
    main()
