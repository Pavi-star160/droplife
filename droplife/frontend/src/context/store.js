import { create } from "zustand";
import { getProfile } from "../services/auth.js";

export const useAuthStore = create((set, get) => ({
  token: localStorage.getItem("dl_token") || null,
  user: null,
  hydrating: false,
  authError: null,
  backendError: null,
  lastAI: null,
  setLastAI: (ai) => set({ lastAI: ai }),
  setAuth: (token, user) => {
    localStorage.setItem("dl_token", token);
    set({ token, user });
  },
  setBackendError: (msg) => set({ backendError: msg }),
  logout: () => {
    localStorage.removeItem("dl_token");
    set({ token: null, user: null, lastAI: null });
  },
  hydrate: async () => {
    const token = get().token;
    if (!token) return;
    set({ hydrating: true, authError: null });
    try {
      const profile = await getProfile();
      set({ user: profile });
    } catch (err) {
      console.error('hydrate failed', err);
      localStorage.removeItem("dl_token");
      set({ token: null, user: null, authError: 'Failed to load user profile' });
      // if the error does not include a response payload we assume
      // network/CORS problem and propagate it to the global banner
      if (!err.response) {
        set({ backendError: 'Cannot reach backend server. Please make sure the API is running.' });
      }
    } finally {
      set({ hydrating: false });
    }
  }
}));

useAuthStore.getState().hydrate();
