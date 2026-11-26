import { recoveryApi } from "../../api/recovery.js";
import { errorText } from "../../components/common/fields.js";
import { empty, pageHeading, section } from "../../components/common/panel.js";
import { table } from "../../components/common/table.js";
import { recoveryStatus } from "../../components/recovery/status.js";
import { el } from "../../utils/dom.js";
import { download, time } from "../../utils/format.js";

function detailPanel(config, batch, material) {
  const issue = errorText();
  const button = el("button", {type: "button", onclick: async () => {
    button.disabled = true;
    try {
      const response = await recoveryApi.evidence(batch.site_code, batch.batch_no);
      await download(response, `recovery-${batch.site_code}-${batch.batch_no}.json`);
    } catch (error) {
      issue.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  }}, "下载恢复证据");
  return el("div", {class: "stack", id: "batch-detail"},
    el("div", {class: "signature"},
      el("strong", {}, `${batch.site_code} / ${batch.batch_no}`),
      el("p", {}, `资料编号：${batch.material_code || "待补"} · 来源来件：${batch.source_delivery}`),
      el("time", {}, `更新于 ${time(batch.updated_at)}`)),
    el("dl", {class: "metrics"},
      el("div", {}, el("dt", {}, "原结果摘要"), el("dd", {}, batch.result_digest || "—")),
      el("div", {}, el("dt", {}, "签核状态"),
        el("dd", {}, batch.signoff_payload ? config.signoff_states[batch.signoff_state] || "已挂签核" : "暂无签核"))),
    el("details", {}, el("summary", {}, "原结果 result"),
      el("pre", {}, JSON.stringify(batch.result_payload, null, 2) || "—")),
    el("details", {}, el("summary", {}, "备份签核 signoff"),
      el("pre", {}, JSON.stringify(batch.signoff_payload, null, 2) || "—")),
    el("details", {}, el("summary", {}, "原资料 material"),
      el("pre", {}, material ? JSON.stringify(material.payload, null, 2) : "资料待补")),
    button, issue);
}

export async function recoveryBatchesPage(config) {
  const [batches, materials] = await Promise.all([
    recoveryApi.batches(), recoveryApi.materials()]);
  const materialIndex = new Map(materials.map(item => [`${item.site_code}/${item.material_code}`, item]));
  const filter = el("select", {"aria-label": "按状态筛选", onchange: event => {
    const value = event.target.value;
    batchesTable.querySelectorAll("tbody tr").forEach((row, index) => {
      row.style.display = !value || batches[index].status === value ? "" : "none";
    });
  }}, [el("option", {value: ""}, "全部状态"),
    ...Object.entries(config.statuses).map(([key, label]) => el("option", {value: key}, label))]);

  let selected = batches[0] || null;
  const detail = el("div", {});
  function renderDetail(batch) {
    selected = batch;
    const material = batch.material_code
      ? materialIndex.get(`${batch.site_code}/${batch.material_code}`) : null;
    detail.replaceChildren(detailPanel(config, batch, material));
  }
  if (selected) renderDetail(selected);

  const batchesTable = table(["站点", "批次", "状态", "资料", "签核", "更新时间"],
    batches.map(batch => [
      el("a", {href: "#", onclick: event => {
        event.preventDefault();
        renderDetail(batch);
      }}, batch.site_code),
      batch.batch_no, recoveryStatus(batch.status),
      batch.material_code || "待补", batch.signoff_payload ? "已签" : "—", time(batch.updated_at)]),
    "恢复批次");

  return el("div", {class: "page"},
    pageHeading(config.modules[2], "资料齐套连同原结果、备份签核一起恢复；待补与核对状态在此跟踪。"),
    filter,
    el("div", {class: "split case-split"},
      section("恢复批次", batches.length ? batchesTable : empty("暂无批次，先录入备份来件。")),
      section(selected ? `${selected.site_code} / ${selected.batch_no}` : "批次详情",
        selected ? detail : empty("选择左侧批次查看资料、原结果与签核。"))));
}
