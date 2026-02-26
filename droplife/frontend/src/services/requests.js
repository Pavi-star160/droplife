import api from "./api.js";

export async function createBloodRequest(payload) {
  const res = await api.post("/create_request", payload);
  return res.data;
}

export async function getNearbyDonors() {
  const res = await api.get("/nearby_donors");
  return res.data;
}

export async function rewardUpdate(delta) {
  const res = await api.post("/reward_update", { delta });
  return res.data;
}

export async function triggerDisasterMode(payload) {
  const res = await api.post("/disaster_mode", payload);
  return res.data;
}

export async function getDisasterStatus() {
  const res = await api.get("/disaster_status");
  return res.data;
}

export async function setDisasterActive(active) {
  const res = await api.post("/disaster_activate", { active });
  return res.data;
}

export async function getMyRequests() {
  const res = await api.get("/my_requests");
  return res.data;
}

export async function updateRequestStatus(request_id, status) {
  const res = await api.post("/request_status", { request_id, status });
  return res.data;
}

export async function getNotifications() {
  const res = await api.get("/notifications");
  return res.data;
}

export async function markNotificationsRead(notification_id) {
  const res = await api.post("/notifications/read", { notification_id });
  return res.data;
}
