"""换机备份点验恢复的领域逻辑。

备份包（delivery）乱序送到，每个包可能携带三类载体：
- material：站点的原始资料；
- result：某批次的原结果；
- signoff：某批次在备份里的签核。

同站同编号的资料、批次、签核各归原站（以 site_code 隔离）。本模块只保留纯函数，
数据库状态机在 services/recovery.py 中实现，便于离线单测。
"""
from src.utils.serial import canonical_json, content_digest

# 载体类型
MATERIAL = "material"
RESULT = "result"
SIGNOFF = "signoff"

# 批次恢复状态
PENDING = "pending"        # 缺原资料，待补
RESTORED = "restored"      # 资料与原结果齐备，已恢复
CONFLICT = "conflict"      # 同批次结果/资料冲突，来件留待核对

# 冲突来源
MATERIAL_CONFLICT = "material_conflict"
RESULT_CONFLICT = "result_conflict"

# 待核对冲突的处理状态
HOLD = "hold"
RESOLVED = "resolved"

# 签核归属
BOUND = "bound"            # 已挂到恢复批次
ORPHAN = "orphan"          # 批次尚未恢复，暂存待补


def digest_of(payload):
    """对任意 JSON 载体计算稳定摘要，用于冲突判定与证据留存。"""
    return content_digest(payload)


def same_payload(left, right):
    return canonical_json(left) == canonical_json(right)


def validate_delivery(data):
    """校验一次备份来件的外层结构。"""
    if not isinstance(data, dict):
        raise ValueError("备份来件须为对象")
    site_code = data.get("site_code")
    if not isinstance(site_code, str) or not site_code.strip() or len(site_code) > 24:
        raise ValueError("site_code 须为 1–24 位站点编号")
    delivery_code = data.get("delivery_code")
    if not isinstance(delivery_code, str) or not delivery_code.strip() or len(delivery_code) > 64:
        raise ValueError("delivery_code 须为 1–64 位来件编号")
    material = data.get("material")
    result = data.get("result")
    signoff = data.get("signoff")
    if material is None and result is None and signoff is None:
        raise ValueError("备份来件至少携带资料、批次结果或签核中的一类")
    batch_no = data.get("batch_no")
    if (result is not None or signoff is not None) and (
        not isinstance(batch_no, str) or not batch_no.strip() or len(batch_no) > 48
    ):
        raise ValueError("携带批次结果或签核时，batch_no 须为 1–48 位批次编号")
    if material is not None and not isinstance(material, dict):
        raise ValueError("资料载体须为对象")
    if result is not None and not isinstance(result, dict):
        raise ValueError("批次结果载体须为对象")
    if signoff is not None and not isinstance(signoff, dict):
        raise ValueError("签核载体须为对象")
    return {
        "site_code": site_code.strip(),
        "delivery_code": delivery_code.strip(),
        "batch_no": batch_no.strip() if isinstance(batch_no, str) else None,
        "material": material,
        "result": result,
        "signoff": signoff,
    }


def classify_batch(material_ready, has_conflict):
    """根据资料齐备与冲突情况推导批次状态。"""
    if has_conflict:
        return CONFLICT
    if material_ready:
        return RESTORED
    return PENDING
