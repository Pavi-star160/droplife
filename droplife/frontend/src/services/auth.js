import api from "./api.js";

export async function signup(data) {
  const res = await api.post("/signup", data);
  return res.data;
}

export async function login(data) {
  const res = await api.post("/login", data);
  return res.data;
}

export async function getProfile() {
  const res = await api.get("/user_profile");
  return res.data;
}
