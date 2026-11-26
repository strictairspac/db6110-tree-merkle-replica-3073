const routes = ["dashboard", "deliveries", "batches", "conflicts"];

export function parseRecoveryHash(hash) {
  // 恢复工作台统一使用 #/recovery/... 前缀，与原 Merkle 工作台的 hash 区分。
  const parts = hash.replace(/^#\/?/, "").split("/");
  if (parts[0] !== "recovery") return null;
  const name = routes.includes(parts[1]) ? parts[1] : "dashboard";
  const id = /^\d+$/.test(parts[2] || "") ? Number(parts[2]) : null;
  return {name, id, raw: parts.slice(1)};
}

export function activeRecoveryRoute() {
  return parseRecoveryHash(location.hash);
}

export function isRecoveryRoute() {
  return parseRecoveryHash(location.hash) !== null;
}

export function recoveryNavigate(route) {
  location.hash = `/recovery/${route}`;
}

export { routes as recoveryRoutes };
