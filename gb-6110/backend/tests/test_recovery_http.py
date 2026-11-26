"""HTTP 链路：鉴权、角色权限、来件受理、冲突核对、证据导出。"""
from fastapi.testclient import TestClient

from tests._harness import Checker, build_harness
from src.controllers import access
from src.main import app
from src.constants.roles import Role


def as_role(role):
    app.dependency_overrides[access.identity] = lambda: {"username": role, "role": Role(role)}


def no_auth():
    app.dependency_overrides.pop(access.identity, None)


def main():
    # 执行期建独立库。TestClient 不进入 with 时不会触发 app 的 lifespan，
    # 因而不会用占位引擎建表/播种，路由使用的是 build_harness() 同步过的引擎。
    build_harness()
    check = Checker()
    client = TestClient(app)

    no_auth()
    check.check("未登录读取被拒 401", client.get("/recovery/batches").status_code == 401)

    as_role("viewer")
    check.check("viewer 不能登记站点 403",
                client.post("/recovery/sites", json={"site_code": "HS-01", "name": "西河原站"}).status_code == 403)

    as_role("operator")
    check.check("operator 登记站点 201",
                client.post("/recovery/sites", json={"site_code": "HS-01", "name": "西河原站"}).status_code == 201)

    r = client.post("/recovery/deliveries", json={
        "delivery_code": "H-001", "site_code": "HS-01", "batch_no": "B-100",
        "result": {"summary": "西河晨班", "tag": "r1"}})
    check.check("接结果来件 202", r.status_code == 202, r.text)
    check.check("待补状态回传", r.json()["effects"]["batch_status"] == "pending", r.text)
    check.check("批次查询为待补",
                client.get("/recovery/batches?site_code=HS-01").json()[0]["status"] == "pending")

    r = client.post("/recovery/deliveries", json={
        "delivery_code": "H-002", "site_code": "HS-01", "batch_no": "B-100",
        "material_code": "M-100", "material": {"street": "槐河路", "trees": 48}})
    check.check("补料来件 202", r.status_code == 202, r.text)
    check.check("补料后转已恢复", r.json()["effects"]["batch_status"] == "restored", r.text)

    r = client.post("/recovery/deliveries", json={
        "delivery_code": "H-003", "site_code": "HS-01", "batch_no": "B-100",
        "signoff": {"reviewer": "r", "note": "后到签核", "signed_at": "2026-11-21T15:30+08:00"}})
    check.check("后到签核补挂", r.json()["effects"]["signoff"] == "bound", r.text)

    client.post("/recovery/deliveries", json={
        "delivery_code": "H-004", "site_code": "HS-01", "batch_no": "B-200", "material_code": "M-200",
        "material": {"v": 1}, "result": {"tag": "r3"}, "signoff": {"note": "已签"}})
    r = client.post("/recovery/deliveries", json={
        "delivery_code": "H-005", "site_code": "HS-01", "batch_no": "B-200",
        "result": {"tag": "r3-old"}})
    check.check("冲突来件仍受理",
                r.status_code == 202 and r.json()["effects"]["result"] == "conflict", r.text)

    r = client.post("/recovery/deliveries", json={
        "delivery_code": "H-001", "site_code": "HS-01", "batch_no": "B-100",
        "result": {"summary": "西河晨班", "tag": "r1"}})
    check.check("重复来件幂等", r.json()["duplicate"] is True, r.text)

    as_role("operator")
    conflict_id = client.get("/recovery/conflicts?state=hold").json()[0]["id"]
    check.check("operator 不能核对冲突 403",
                client.post(f"/recovery/conflicts/{conflict_id}/resolve").status_code == 403)

    as_role("reviewer")
    r = client.post(f"/recovery/conflicts/{conflict_id}/resolve")
    check.check("reviewer 核对冲突 200",
                r.status_code == 200 and r.json()["state"] == "resolved", r.text)
    restored = client.get("/recovery/batches?site_code=HS-01&status=restored").json()
    check.check("核对后 B-200 回到已恢复", any(b["batch_no"] == "B-200" for b in restored), str(restored))

    r = client.get("/recovery/sites/HS-01/batches/B-100/evidence")
    check.check("证据导出 200",
                r.status_code == 200 and r.headers["content-type"].startswith("application/json"), r.text)
    bundle = r.json()
    check.check("证据含资料/批次/冲突三段", set(bundle.keys()) == {"batch", "material", "conflicts"})
    check.check("证据内签核完整", bundle["batch"]["signoff_payload"]["note"] == "后到签核")
    check.check("未知批次证据 404",
                client.get("/recovery/sites/NOPE/batches/B-1/evidence").status_code == 404)

    as_role("operator")
    check.check("空载体 422",
                client.post("/recovery/deliveries",
                            json={"delivery_code": "H-X", "site_code": "HS-01"}).status_code == 422)
    check.check("未知站点 404", client.post("/recovery/deliveries", json={
        "delivery_code": "H-Y", "site_code": "GHOST", "batch_no": "B-9", "result": {"x": 1}}).status_code == 404)

    check.summary()


if __name__ == "__main__":
    main()
