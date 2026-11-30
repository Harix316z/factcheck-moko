const BASE = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");

function clientId() {
  let id = localStorage.getItem("factora_client_id");
  if (!id) { id = crypto.randomUUID(); localStorage.setItem("factora_client_id", id); }
  return id;
}

async function call(path, options = {}) {
  let res;
  try {
    res = await fetch(BASE + path, {
      ...options,
      headers: { "Content-Type": "application/json", "X-Client-Id": clientId() },
    });
  } catch {
    throw new Error("Cannot reach the Factora server. It may be waking up – wait 30 seconds and try again.");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const d = data.detail;
    throw new Error(Array.isArray(d) ? d.map((e) => e.msg.replace("Value error, ", "")).join(" ") : d || "Something went wrong.");
  }
  return data;
}

export const verify = (payload) => call("/api/verify", { method: "POST", body: JSON.stringify(payload) });
export const getHistory = () => call("/api/history");
export const getReport = (id) => call(`/api/history/${id}`);
export const clearHistory = () => call("/api/history", { method: "DELETE" });
