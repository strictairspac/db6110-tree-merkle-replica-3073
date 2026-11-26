import { recoveryApi } from "../api/recovery.js";
import { validateRecoveryConfig } from "../types/recovery.js";

let configuration;

export async function recoveryConfig() {
  if (!configuration) configuration = validateRecoveryConfig(await recoveryApi.config());
  return configuration;
}
