export const RecoveryStates = Object.freeze({
  pending: "待补资料",
  restored: "已恢复",
  conflict: "留待核对",
});

export const ConflictStates = Object.freeze({
  hold: "待核对",
  resolved: "已核对",
});

export const CarrierLabels = Object.freeze({
  material: "原资料",
  result: "原结果",
  signoff: "备份签核",
});

export const KindLabels = Object.freeze({
  material_conflict: "资料冲突",
  result_conflict: "结果冲突",
  signoff_conflict: "签核冲突",
});

export const RecoveryActions = Object.freeze({
  recovery_site: "登记站点",
  recovery_delivery: "接到来件",
  recovery_batch: "建立批次",
  recovery_conflict: "留存冲突",
  recovery_resolve: "核对完成",
});
