// The RCS baseline runs entirely on the local machine. There is no hosted
// fallback: set VITE_API_URL (and optionally VITE_WS_URL) to point elsewhere.
const DEFAULT_API_BASE = "http://localhost:8000";

const configuredApi = (import.meta.env.VITE_API_URL as string | undefined)?.trim();

export const API_BASE = (configuredApi || DEFAULT_API_BASE).replace(/\/+$/, "");

const configuredWs = (import.meta.env.VITE_WS_URL as string | undefined)?.trim();

export const WS_BASE = (configuredWs || API_BASE.replace(/^http/, "ws")).replace(/\/+$/, "");
