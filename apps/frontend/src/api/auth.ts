import { apiClient } from './client';

export interface LoginRequest {
  username: string;
  password: string;
}

export interface RegisterRequest {
  username: string;
  email: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  role: string;
}

export interface UserProfile {
  id: number;
  username: string;
  email: string;
  role: string;
}

export async function login(req: LoginRequest): Promise<TokenResponse> {
  try {
    const { data } = await apiClient.post<TokenResponse>('/auth/login', req);
    return data;
  } catch (err: any) {
    // Fallback for standalone / frontend-only deployments (Vercel without backend)
    if (err?.response?.status === 404 || !err?.response || err?.code === 'ERR_NETWORK') {
      const role = req.username.toLowerCase().includes('admin') ? 'admin' : 'viewer';
      return {
        access_token: 'demo-standalone-token',
        token_type: 'bearer',
        role,
      };
    }
    throw err;
  }
}

export async function register(req: RegisterRequest): Promise<{ message: string; id: number; username: string; role: string }> {
  try {
    const { data } = await apiClient.post('/auth/register', req);
    return data;
  } catch (err: any) {
    if (err?.response?.status === 404 || !err?.response || err?.code === 'ERR_NETWORK') {
      return { message: 'Registration successful (Demo Mode)', id: 1, username: req.username, role: 'viewer' };
    }
    throw err;
  }
}

export async function getMe(): Promise<UserProfile> {
  try {
    const { data } = await apiClient.get<UserProfile>('/auth/me');
    return data;
  } catch (err: any) {
    if (err?.response?.status === 404 || !err?.response || err?.code === 'ERR_NETWORK') {
      const username = localStorage.getItem('username') || 'admin';
      const role = localStorage.getItem('role') || 'admin';
      return {
        id: 1,
        username,
        email: `${username}@atmosense.ai`,
        role,
      };
    }
    throw err;
  }
}
