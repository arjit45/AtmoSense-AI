import { create } from 'zustand';
import * as authApi from '../api/auth';

interface AuthState {
  token: string | null;
  role: string | null;
  username: string | null;
  isAuthenticated: boolean;
  login: (username: string, password: string) => Promise<void>;
  register: (username: string, email: string, password: string) => Promise<void>;
  logout: () => void;
  checkAuth: () => Promise<boolean>;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  token: localStorage.getItem('token') || 'demo-standalone-token',
  role: localStorage.getItem('role') || 'admin',
  username: localStorage.getItem('username') || 'admin',
  isAuthenticated: true,

  login: async (username: string, password: string) => {
    const res = await authApi.login({ username, password });
    localStorage.setItem('token', res.access_token);
    localStorage.setItem('role', res.role);
    localStorage.setItem('username', username);
    set({ token: res.access_token, role: res.role, username, isAuthenticated: true });
  },

  register: async (username: string, email: string, password: string) => {
    await authApi.register({ username, email, password });
    // Auto-login after register
    await get().login(username, password);
  },

  logout: () => {
    localStorage.removeItem('token');
    localStorage.removeItem('role');
    localStorage.removeItem('username');
    set({ token: null, role: null, username: null, isAuthenticated: false });
  },

  checkAuth: async () => {
    const token = localStorage.getItem('token');
    if (!token) {
      set({ isAuthenticated: false });
      return false;
    }
    try {
      const profile = await authApi.getMe();
      set({ username: profile.username, role: profile.role, isAuthenticated: true });
      return true;
    } catch {
      localStorage.removeItem('token');
      localStorage.removeItem('role');
      localStorage.removeItem('username');
      set({ token: null, role: null, username: null, isAuthenticated: false });
      return false;
    }
  },
}));
