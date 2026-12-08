import { create } from "zustand";
import type { Role } from "@/features/authentication/types";

export interface AuthSession {
  access_token: string;
  refresh_token?: string;
  expires_at?: number;
  user: { id: string; email: string };
}

interface AuthState {
  session: AuthSession | null;
  role: Role | null;
  ready: boolean;
  setSession: (session: AuthSession | null) => void;
  setRole: (role: Role | null) => void;
  setReady: (ready: boolean) => void;
  clear: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  session: null,
  role: null,
  ready: false,
  setSession: (session) =>
    set((state) => ({
      session,
      role: state.session?.user.id === session?.user.id ? state.role : null,
    })),
  setRole: (role) => set({ role }),
  setReady: (ready) => set({ ready }),
  clear: () => set({ session: null, role: null }),
}));
