import { recoveryApi } from "../../api/recovery.js";
import { errorText, field } from "../../components/common/fields.js";
import { empty, pageHeading, section } from "../../components/common/panel.js";
import { table } from "../../components/common/table.js";
import { submit } from "../../hooks/submit.js";
import { CarrierLabels } from "../../constants/recovery.js";
import { el } from "../../utils/dom.js";
import { cell } from "../../utils/format.js";

function siteForm(onDone) {
  const form = el("form", {id: "site-form"},
    field("站点编号", el("input", {name: "site_code", required: true, maxlength: 24, placeholder: "ST-01"})),
    field("站点名称", el("input", {name: "name", required: true, minlength: 2, maxlength: 120})),
    errorText(), el("button", {type: "submit"}, "登记原站"));
  submit(form, async values => {
    await recoveryApi.createSite(Object.fromEntries(values));
    onDone();
  });
  return form;
}

function carrierField(label, name) {
  return field(label, el("textarea", {name, rows: 4, spellcheck: "false",
    placeholder: "JSON 对象；留空表示该来件不含此载体"}));
}

function deliveryForm(sites, onDone) {
  const siteOptions = sites.map(site => el("option", {value: site.site_code},
    `${site.site_code} · ${site.name}`));
  const form = el("form", {id: "delivery-form"},
    field("来件编号（幂等键）", el("input", {name: "delivery_code", required: true, maxlength: 64,
      placeholder: "D-001，重复提交不会重复入库"})),
    field("原站", el("select", {name: "site_code", required: true}, siteOptions)),
    field("批次编号", el("input", {name: "batch_no", maxlength: 48,
      placeholder: "携带结果或签核时必填，如 B-100"})),
    field("资料编号", el("input", {name: "material_code", maxlength: 48,
      placeholder: "携带资料时填，如 M-100；留空则取批次编号"})),
    carrierField("原资料 material", "material"),
    carrierField("原结果 result", "result"),
    carrierField("备份签核 signoff", "signoff"),
    el("p", {class: "empty"}, "三类载体至少填一类；可只发签核（后到补签）。"),
    errorText(), el("button", {type: "submit"}, "接收入库"));
  submit(form, async values => {
    const data = Object.fromEntries(values);
    for (const key of ["material", "result", "signoff"]) {
      const text = data[key]?.trim();
      if (!text) { delete data[key]; continue; }
      try { data[key] = JSON.parse(text); }
      catch { throw new Error(`${CarrierLabels[key]} JSON 无法解析`); }
    }
    for (const key of ["batch_no", "material_code"]) {
      if (!data[key]?.trim()) delete data[key];
    }
    if (!data.material && !data.result && !data.signoff) {
      throw new Error("至少需要一类载体");
    }
    const outcome = await recoveryApi.ingest(data);
    onDone(outcome);
  });
  return form;
}

export async function recoveryDeliveriesPage(config, user) {
  const refresh = () => location.reload();
  let sites = await recoveryApi.sites();
  const resultBox = el("div", {class: "stack"});
  function showOutcome(outcome) {
    if (!outcome) return;
    const effects = Object.entries(outcome.effects).map(([key, value]) =>
      el("span", {class: `chip chip-${value}`}, `${key}: ${value}`));
    resultBox.replaceChildren(
      el("div", {class: "panel outcome"},
        el("h2", {}, outcome.duplicate ? "来件已处理（幂等跳过）" : "来件已接收"),
        el("p", {}, `来件 ${outcome.delivery_code} · 原站 ${outcome.site_code}` +
          (outcome.batch_no ? ` · 批次 ${outcome.batch_no}` : "")),
        el("div", {class: "diagram"}, effects)));
  }
  const isOperator = user.role === "operator";
  return el("div", {class: "page"},
    pageHeading(config.modules[1], "备份乱序送到也没关系：按自然键归集，同号各归原站，重复来件自动跳过。"),
    resultBox,
    el("div", {class: "split"},
      section("登记原站", isOperator ? siteForm(refresh) : empty("仅资料操作员可登记站点。")),
      section("录入备份来件", sites.length && isOperator ? deliveryForm(sites, showOutcome) :
        empty(isOperator ? "先登记至少一个原站。" : "仅资料操作员可录入来件。"))),
    section("载体口径", table(["载体", "含义", "冲突处理"], [
      ["material", cell(CarrierLabels.material), "不同版本不覆盖，登记资料冲突留待核对"],
      ["result", cell(CarrierLabels.result), "不同摘要不覆盖，已恢复批次照常查询"],
      ["signoff", cell(CarrierLabels.signoff), "后到签核补挂；内容不一致则留待核对"],
    ], "载体口径")));
}
