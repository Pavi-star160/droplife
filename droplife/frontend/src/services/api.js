import axios from "axios";
const API_BASE = import.meta.env.VITE_API_BASE || "/api";
const api = axios.create({ baseURL: API_BASE, timeout: 12000 });
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("dl_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});
export default api;
