import axios from "axios";

// determine base URL for API calls. VITE_API_BASE overrides everything.
// In development we use http://127.0.0.1:8000. For production builds
// served locally (e.g. via `python -m http.server`) we also want to
// point to the local backend by default when the site is served from
// localhost. Otherwise use the relative `/api` path so a reverse proxy
// can handle requests in production.
const envBase = import.meta.env.VITE_API_BASE;
let API_BASE = envBase;
if (!API_BASE) {
  if (import.meta.env.DEV) {
    API_BASE = "http://127.0.0.1:8000";
  } else {
    // running a production build — if the page is on localhost, assume
    // the backend is on localhost:8000 so static serving works out of box.
    if (typeof window !== "undefined") {
      const host = window.location.hostname;
      if (host === "localhost" || host === "127.0.0.1") {
        API_BASE = "http://127.0.0.1:8000";
      } else {
        API_BASE = "/api";
      }
    } else {
      API_BASE = "/api";
    }
  }
}

console.debug("api base url is", API_BASE);

const api = axios.create({ baseURL: API_BASE, timeout: 12000 });

// attach bearer token automatically
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("dl_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// global error interceptor: convert network errors into a thrown
// object with a friendly message so UI can display it.  also record
// backend connectivity issues in the central store so guards can avoid
// redirect loops.
import { useAuthStore } from "../context/store.js";

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response) {
      // server responded with a status, just propagate
      return Promise.reject(err);
    }
    // network error or CORS issue
    const msg = `Cannot reach backend server at ${API_BASE}. Please make sure the API is running.`;
    console.error(msg, err);
    // update store so route guards know about the outage
    try {
      useAuthStore.getState().setBackendError(msg);
    } catch {}
    return Promise.reject({
      response: { data: { detail: msg } },
      originalError: err,
    });
  }
);

// expose the base url for other modules (e.g. websockets)
export { API_BASE };

export function wsUrl(path = "/ws") {
  // if API_BASE starts with http we convert to ws/wss accordingly
  let base = API_BASE;
  if (base.startsWith("http")) {
    const proto = base.startsWith("https") ? "wss" : "ws";
    base = base.replace(/^https?/, proto);
  }
  // if it is a relative path ("/api") we infer location origin
  if (base.startsWith("/")) {
    const locProto = window.location.protocol === "https:" ? "wss" : "ws";
    base = `${locProto}://${window.location.host}`;
  }
  return `${base}${path}`;
}

export default api;
