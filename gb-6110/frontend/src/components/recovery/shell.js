import { el } from "../../utils/dom.js";
import { recoveryRoutes } from "../../router/recovery.js";
import { Roles } from "../../constants/roles.js";

export function recoveryShell(config, user, route, page, signOut) {
  const links = recoveryRoutes.map((name, index) => el("a", {
    href: `#/recovery/${name}`, "aria-current": route.name === name ? "page" : null,
  }, config.modules[index]));
  return el("div", {class: "shell"},
    el("aside", {class: "rail"},
      el("a", {class: "brand", href: "#/recovery/dashboard"}, config.title),
      el("p", {class: "rail-direction"}, config.direction),
      el("nav", {"aria-label": "恢复模块"}, links),
      el("div", {class: "rail-user"},
        el("a", {href: "#overview", class: "quiet"}, "返回点验工作台"),
        el("span", {}, Roles[user.role] || user.role),
        el("button", {class: "quiet", onclick: signOut, type: "button"}, "退出"))),
    el("main", {id: "content", class: "workspace", "data-route": `recovery/${route.name}`}, page));
}
