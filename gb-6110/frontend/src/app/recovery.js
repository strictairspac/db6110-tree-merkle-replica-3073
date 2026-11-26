import { recoveryShell } from "../components/recovery/shell.js";
import { activeRecoveryRoute } from "../router/recovery.js";
import { clearSession, session } from "../stores/session.js";
import { recoveryConfig } from "../stores/recovery.js";
import { el } from "../utils/dom.js";
import { login } from "../pages/login.js";
import { recoveryDashboard } from "../pages/recovery/dashboard.js";
import { recoveryDeliveriesPage } from "../pages/recovery/deliveries.js";
import { recoveryBatchesPage } from "../pages/recovery/batches.js";
import { recoveryConflictsPage } from "../pages/recovery/conflicts.js";

const root = document.querySelector("#app");
let active;

export async function bootRecovery() {
  active?.abort();
  const token = new AbortController();
  active = token;
  const user = session();
  const route = activeRecoveryRoute();
  try {
    const config = await recoveryConfig();
    if (token.signal.aborted) return true;
    if (!user) {
      root.replaceChildren(login(config, () => location.reload()));
      return true;
    }
    root.setAttribute("aria-busy", "true");
    const pages = {
      dashboard: () => recoveryDashboard(config),
      deliveries: () => recoveryDeliveriesPage(config, user),
      batches: () => recoveryBatchesPage(config),
      conflicts: () => recoveryConflictsPage(config, user),
    };
    const page = await pages[route.name]();
    if (!token.signal.aborted) {
      root.replaceChildren(recoveryShell(config, user, route, page, () => {
        clearSession();
        location.hash = "overview";
        location.reload();
      }));
      window.scrollTo(0, 0);
    }
  } catch (error) {
    if (token.signal.aborted) return true;
    root.replaceChildren(el("section", {class: "panel error-screen"},
      el("h1", {}, "恢复工作台暂时无法加载"), el("p", {role: "alert"}, error.message),
      el("button", {type: "button", onclick: () => location.reload()}, "重试")));
  } finally {
    if (!token.signal.aborted) root.removeAttribute("aria-busy");
  }
  return true;
}
