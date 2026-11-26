import { RecoveryStates } from "../../constants/recovery.js";
import { el } from "../../utils/dom.js";

export function recoveryStatus(value) {
  return el("span", {class: `status state-recovery-${value}`, "data-state": value},
    RecoveryStates[value] || value);
}
