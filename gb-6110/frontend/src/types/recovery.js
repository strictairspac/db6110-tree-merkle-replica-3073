/**
 * @typedef {{id:number, site_code:string, name:string, created_by:string}} RecoverySite
 * @typedef {{id:number, site_code:string, batch_no:string, status:string, material_code:string|null,
 *   result_payload:Object|null, result_digest:string|null, signoff_payload:Object|null,
 *   signoff_state:string|null, source_delivery:string, actor:string, created_at:number, updated_at:number}} RecoveryBatch
 * @typedef {{id:number, site_code:string, batch_no:string, kind:string, state:string,
 *   source_delivery:string, detail:string, actor:string, created_at:number,
 *   resolved_at:number|null, resolved_by:string|null}} RecoveryConflict
 */

/** 恢复工作台配置在通用字段之外，还带状态与载体词典。 */
export function validateRecoveryConfig(config) {
  if (!config || !Array.isArray(config.modules) || config.modules.length !== 4 ||
      !config.statuses || !config.carriers || !config.title) {
    throw new Error("恢复工作台配置不完整");
  }
  return config;
}
