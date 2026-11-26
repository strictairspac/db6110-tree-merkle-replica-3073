"""换机备份点验恢复的演示来件序列。

两个原站（ST-01 西河、ST-02 东城）。来件故意乱序，覆盖：
- 先到结果但缺资料 → 待补；资料补到 → 已恢复；
- 只带签核的后到包 → 补挂到已恢复批次，签核不丢；
- 同批次结果冲突 → 来件留待核对，已恢复批次照常可查；
- 同号资料/批次/签核按 site_code 各归原站；
- 重复 delivery_code → 幂等跳过。
"""

SITES = [
    {"site_code": "ST-01", "name": "西河原站"},
    {"site_code": "ST-02", "name": "东城原站"},
]


def _result(summary, trees, digest_tag):
    return {"summary": summary, "trees": trees, "tag": digest_tag}


def _signoff(reviewer, note, at):
    return {"reviewer": reviewer, "note": note, "signed_at": at}


# (delivery_code, site, batch, material_code, material, result, signoff)
DELIVERIES = [
    # 1. ST-01 的 B-100 先到结果，没有资料 → 待补
    ("D-001", "ST-01", "B-100", None, None,
     _result("西河晨班点验通过", ["1234", "1235"], "r1"), None),
    # 2. ST-02 同号批次 B-100 完整到达 → 已恢复（各归原站，互不干扰）
    ("D-002", "ST-02", "B-100", "M-100",
     {"street": "东砖街", "trees": 6, "owner": "东城组"},
     _result("东城调序复核一致", ["2210", "2211"], "r2"),
     _signoff("reviewer", "东城备份随包签核", "2026-11-20T09:10+08:00")),
    # 3. ST-01 的 B-100 资料补齐 → 批次转为已恢复（资料、原结果可一起查）
    ("D-003", "ST-01", "B-100", "M-100",
     {"street": "槐河路", "trees": 48, "owner": "西河组"}, None, None),
    # 4. ST-01 的 B-100 后到签核（单独成包）→ 补挂，签核不丢
    ("D-004", "ST-01", "B-100", None, None, None,
     _signoff("reviewer", "西河备份签核后到，准予恢复", "2026-11-21T15:30+08:00")),
    # 5. ST-01 的 B-200 完整包（已签备份）→ 先恢复
    ("D-005", "ST-01", "B-200", "M-200",
     {"street": "栖霞巷", "trees": 30, "owner": "西河组"},
     _result("栖霞巷点验完成", ["1300", "1301"], "r3"),
     _signoff("reviewer", "B-200 已签备份", "2026-11-22T10:00+08:00")),
    # 6. ST-01 的 B-200 早期备份后到，结果不同 → 冲突，来件留待核对
    ("D-006", "ST-01", "B-200", None, None,
     _result("栖霞巷早期版本结果", ["1300", "1301", "1302"], "r3-old"), None),
    # 7. 中断重试：重复 D-001 → 幂等跳过，不重复入库
    ("D-001", "ST-01", "B-100", None, None,
     _result("西河晨班点验通过", ["1234", "1235"], "r1"), None),
]
