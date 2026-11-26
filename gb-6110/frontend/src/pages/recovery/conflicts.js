import { recoveryApi } from "../../api/recovery.js";
import { errorText } from "../../components/common/fields.js";
import { empty, pageHeading, section } from "../../components/common/panel.js";
import { table } from "../../components/common/table.js";
import { ConflictStates, KindLabels } from "../../constants/recovery.js";
import { el } from "../../utils/dom.js";
import { time } from "../../utils/format.js";

export async function recoveryConflictsPage(config, user) {
  const issue = errorText();
  async function load() {
    const conflicts = await recoveryApi.conflicts();
    const isReviewer = user.role === "reviewer";
    const rows = conflicts.map(item => {
      const cells = [
        item.site_code, item.batch_no,
        KindLabels[item.kind] || item.kind,
        ConflictStates[item.state] || item.state,
        item.source_delivery, item.detail, time(item.created_at),
        item.resolved_by ? `${item.resolved_by} · ${time(item.resolved_at)}` : "—",
      ];
      if (item.state === "hold") {
        const button = el("button", {type: "button", onclick: async () => {
          button.disabled = true;
          try {
            await recoveryApi.resolve(item.id);
            const next = await load();
            root.replaceChildren(next);
          } catch (error) {
            issue.textContent = error.message;
            button.disabled = false;
          }
        }}, "标记已核对");
        cells.push(isReviewer ? button : "待复核员处理");
      } else {
        cells.push("已闭环");
      }
      return cells;
    });
    return section("待补与核对", conflicts.length ?
      table(["站点", "批次", "冲突类型", "状态", "来源来件", "说明", "登记时间", "核对信息", "操作"],
        rows, "待补与核对") :
      empty("没有冲突来件。同批次结果或资料不一致时，来件会留在这里而不是覆盖已恢复数据。"));
  }
  const root = el("div", {class: "page"},
    pageHeading(config.modules[3], "来件留待核对，已恢复的批次照常查询；核对完成后批次自动回到可查状态。"), issue);
  root.append(await load());
  return root;
}
