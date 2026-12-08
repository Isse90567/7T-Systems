export interface UserProfile {
  user_id: string;
  full_name?: string | null;
  email?: string;
  phone?: string | null;
  profile_picture?: string | null;
}

export interface UserAccount {
  user_id: string;
  account_status: string;
  created_at?: string;
  updated_at?: string;
}

export interface UserPreferences {
  language: string;
  timezone: string;
  theme: string;
  notifications: {
    email: boolean;
    in_app: boolean;
  };
}

export interface ManagedUser {
  user_id: string;
  full_name?: string | null;
  email?: string;
  account_status?: string;
  role?: string;
  created_at?: string;
  [key: string]: unknown;
}

export interface UserDetail extends ManagedUser {
  profile?: UserProfile;
  account?: UserAccount;
  preferences?: UserPreferences;
}
