import { create } from "zustand";
import { getProfile } from "../services/auth.js";

export const useAuthStore = create((set, get) => ({
  token: localStorage.getItem("dl_token") || null,
  user: null,
  lastAI: null,
  setLastAI: (ai) => set({ lastAI: ai }),
  setAuth: (token, user) => {
    localStorage.setItem("dl_token", token);
    set({ token, user });
  },
  logout: () => {
    localStorage.removeItem("dl_token");
    set({ token: null, user: null, lastAI: null });
  },
  hydrate: async () => {
    const token = get().token;
    if (!token) return;
    try {
      const profile = await getProfile();
      set({ user: profile });
    } catch {
      localStorage.removeItem("dl_token");
      set({ token: null, user: null });
    }
  }
}));

useAuthStore.getState().hydrate();
