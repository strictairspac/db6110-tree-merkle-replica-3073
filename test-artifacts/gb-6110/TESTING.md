# 验收记录 · gb-6110

## 换机备份点验恢复

后端测试位于 `backend/tests`，每个模块使用独立临时 SQLite 库（见 `tests/_harness.py`），不依赖 MySQL/Redis，可在装好 `requirements.txt` 依赖后直接运行：

```sh
cd backend
python -m tests.test_recovery_state   # 领域状态机
python -m tests.test_recovery_seed    # 演示乱序来件种子与幂等
python -m tests.test_recovery_http    # HTTP 链路、鉴权与角色权限
```

### test_recovery_state 覆盖点

- 先到结果缺资料 → `pending`，原结果已留存。
- 两站同号批次各归原站（`site_code` 隔离），互不影响。
- 只带资料的补料包送达后，既有批次 `pending → restored`，挂上资料编号，原结果可一起查。
- 单独后到的签核补绑到已恢复批次，签核不丢，状态仍为已恢复。
- 已签备份先恢复；同批次结果摘要冲突 → 来件留待核对，已恢复结果不被覆盖，批次转 `conflict`。
- 同一 `delivery_code` 重试 → 幂等跳过，来件表、批次表均不重复入库。
- 同类未决冲突只登记一条；复核员核对后批次回到 `restored`。
- 同号资料内容冲突不覆盖原件，登记资料冲突。
- 只带签核且批次不存在 → 建批次挂签核、状态待补。
- **资料先到、批次结果后到** → 结果送达时按「站点+批次号」回查到先入库的资料，批次直接转已恢复并挂上资料编号，证据可回查该资料。
- 空载体返回 422、未知站点返回 404。

### test_recovery_seed 覆盖点

- `domain/recovery_fixtures.py` 的乱序来件序列在全新库落库。
- `seed()` 重复执行幂等：站点 2 个、去重后来件 6 条（含 1 条重复来件只入一次）。
- ST-01 B-100 补料后已恢复且后到签核已补挂；ST-02 同号批次独立恢复；B-200 结果冲突留核且原结果保留。

### test_recovery_http 覆盖点

- 未登录 401；viewer 写操作 403；operator 登记站点/接来件；reviewer 专属核对冲突。
- 来件受理返回 202 与 `effects`；补料驱动状态转 `restored`；后到签核 `bound`；冲突来件仍受理并标记 `conflict`。
- 重复来件 `duplicate=true`；证据导出 200 且含 `batch/material/conflicts` 三段、签核完整；未知批次 404；空载体 422；未知站点 404。

### 前端

- 全部 ES 模块通过 `node --check` 语法校验。
- 相对导入路径静态校验全部可解析。
- 恢复工作台 hash 路由 `#/recovery/...` 解析单测通过，且与原 Merkle 工作台 `#overview` 等路由互斥分流。

### 当前结果

三个后端模块共 60 条断言（state 30、seed 10、http 20），独立运行与同进程任意顺序混跑均通过；每个测试在执行期构建独立临时 SQLite 库，互不污染。

> 完整容器端到端（MySQL 8.0 + Redis + worker）以 `docker compose up -d --build --wait` 启动后，按 README「换机备份点验恢复」一节用 operator/reviewer 账号手工复演。
