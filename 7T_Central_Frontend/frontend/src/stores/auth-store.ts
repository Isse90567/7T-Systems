import { create } from "zustand";

export interface AuthUser {
  id: string;
  email: string;
  user_metadata: Record<string, unknown>;
}

export interface AuthSession {
  access_token: string;
  refresh_token?: string;
  expires_at?: number;
  user: AuthUser;
}

interface AuthState {
  session: AuthSession | null;
  ready: boolean;
  setSession: (session: AuthSession | null) => void;
  updateMetadata: (metadata: Record<string, unknown>) => void;
  setReady: (ready: boolean) => void;
  clear: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  session: null,
  ready: false,
  setSession: (session) => set({ session }),
  updateMetadata: (metadata) =>
    set((state) =>
      state.session
        ? {
            session: {
              ...state.session,
              user: {
                ...state.session.user,
                user_metadata: { ...state.session.user.user_metadata, ...metadata },
              },
            },
          }
        : state,
    ),
  setReady: (ready) => set({ ready }),
  clear: () => set({ session: null }),
}));
