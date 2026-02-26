import api from "./api.js";

export async function signup(data) {
  const res = await api.post("/signup", data);
  const payload = res.data;
  if (!payload.success) {
    throw new Error(payload.message || 'Signup failed');
  }
  return payload;
}

export async function login(data) {
  const res = await api.post("/login", data);
  const payload = res.data;
  if (!payload.success) {
    throw new Error(payload.message || 'Login failed');
  }
  return payload;
}

export async function getProfile() {
  const res = await api.get("/user_profile");
  return res.data;
}
