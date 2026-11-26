"""换机备份点验恢复场景的工作台口径。"""

RECOVERY_CONFIG = {
    "title": "换机备份·批次点验恢复",
    "team": "青徊园护 双站点资料交接组",
    "description": "备份乱序送到也能逐批点验：缺原资料标待补，资料齐套连同原结果与备份签核一起恢复，冲突来件留待核对。",
    "direction": "乱序备份的幂等归集与分批恢复",
    "mechanism": "以站点编号隔离原站，按自然键幂等入库，资料/结果/签核三类载体独立归集、联动恢复。",
    "modules": ["恢复总览", "备份来件", "恢复批次", "待补与核对"],
    "unit": "恢复批次",
    "facts": ["乱序归集", "缺料待补", "齐套恢复", "冲突留核"],
    "statuses": {
        "pending": "待补资料",
        "restored": "已恢复",
        "conflict": "留待核对",
    },
    "signoff_states": {"bound": "已挂签核", "orphan": "暂存待补"},
    "conflict_states": {"hold": "待核对", "resolved": "已核对"},
    "carriers": {"material": "原资料", "result": "原结果", "signoff": "备份签核"},
}
