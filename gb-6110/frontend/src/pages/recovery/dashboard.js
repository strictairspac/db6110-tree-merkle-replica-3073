import { recoveryApi } from "../../api/recovery.js";
import { empty, pageHeading, section } from "../../components/common/panel.js";
import { table } from "../../components/common/table.js";
import { recoveryStatus } from "../../components/recovery/status.js";
import { ConflictStates } from "../../constants/recovery.js";
import { el } from "../../utils/dom.js";
import { time } from "../../utils/format.js";

function metric(label, value) {
  return el("div", {}, el("dt", {}, label), el("dd", {}, String(value)));
}

export async function recoveryDashboard(config) {
  const [sites, batches, conflicts, materials] = await Promise.all([
    recoveryApi.sites(), recoveryApi.batches(), recoveryApi.conflicts(), recoveryApi.materials(),
  ]);
  const count = status => batches.filter(item => item.status === status).length;
  const openConflicts = conflicts.filter(item => item.state === "hold").length;
  const signed = batches.filter(item => item.signoff_payload).length;
  return el("div", {class: "page"},
    pageHeading(config.modules[0], config.description,
      el("a", {class: "button", href: "#/recovery/deliveries"}, "录入备份来件")),
    el("dl", {class: "metrics"},
      metric("原站数量", sites.length),
      metric("原资料", materials.length),
      metric("恢复批次", batches.length),
      metric("已恢复", count("restored")),
      metric("待补资料", count("pending")),
      metric("留待核对", count("conflict")),
      metric("待核对冲突", openConflicts),
      metric("已带签核", signed)),
    el("div", {class: "split"},
      section("原站清单", sites.length ? table(["站点编号", "名称", "登记账号"],
        sites.map(site => [site.site_code, site.name, site.created_by]), "原站清单") :
        empty("先在「备份来件」页登记原站。")),
      section("最近批次", batches.length ? table(["站点", "批次", "状态", "更新时间"],
        batches.slice(0, 6).map(batch => [
          batch.site_code, el("a", {href: `#/recovery/batches`}, batch.batch_no),
          recoveryStatus(batch.status), time(batch.updated_at)]), "最近批次") :
        empty("录入来件后这里出现恢复批次。"))),
    section("待处理核对", openConflicts ? table(["站点", "批次", "类型", "来源来件", "时间"],
      conflicts.filter(item => item.state === "hold").slice(0, 8).map(item =>
        [item.site_code, item.batch_no, item.kind, item.source_delivery, time(item.created_at)]),
      "待处理核对") : empty("没有待核对的冲突来件。")),
    el("p", {class: "empty"}, `冲突状态口径：${Object.entries(ConflictStates)
      .map(([key, value]) => `${value}（${key}）`).join("、")}`));
}
