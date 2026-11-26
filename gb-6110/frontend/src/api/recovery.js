import { request } from "./http.js";

export const recoveryApi = {
  config: () => request("/recovery-workbench"),
  sites: () => request("/recovery/sites"),
  createSite: data => request("/recovery/sites", {method: "POST", data}),
  ingest: data => request("/recovery/deliveries", {method: "POST", data}),
  batches: (siteCode, status) => {
    const params = new URLSearchParams();
    if (siteCode) params.set("site_code", siteCode);
    if (status) params.set("status", status);
    const query = params.toString();
    return request(`/recovery/batches${query ? `?${query}` : ""}`);
  },
  materials: siteCode => request(`/recovery/materials${siteCode ? `?site_code=${encodeURIComponent(siteCode)}` : ""}`),
  conflicts: (siteCode, state) => {
    const params = new URLSearchParams();
    if (siteCode) params.set("site_code", siteCode);
    if (state) params.set("state", state);
    const query = params.toString();
    return request(`/recovery/conflicts${query ? `?${query}` : ""}`);
  },
  resolve: id => request(`/recovery/conflicts/${id}/resolve`, {method: "POST"}),
  evidence: (siteCode, batchNo) =>
    request(`/recovery/sites/${encodeURIComponent(siteCode)}/batches/${encodeURIComponent(batchNo)}/evidence`, {raw: true}),
};
