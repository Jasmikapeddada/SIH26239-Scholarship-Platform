import { createContext, useContext } from 'react';
import type { MeResponse } from '../../api/types';

export type AuthStatus = 'loading' | 'authenticated' | 'anonymous';

export interface LoginInput {
  email: string;
  password: string;
}

export interface RegisterInput {
  email: string;
  full_name: string;
  password: string;
  mobile?: string;
}

export interface ChangePasswordInput {
  current_password: string;
  new_password: string;
}

export interface AuthContextValue {
  status: AuthStatus;
  user: MeResponse | null;
  login(input: LoginInput): Promise<MeResponse>;
  register(input: RegisterInput): Promise<MeResponse>;
  logout(): Promise<void>;
  /** Fetch the signed-in user again after a profile change. */
  reloadUser(): Promise<void>;
  changePassword(input: ChangePasswordInput): Promise<MeResponse>;
}

export const AuthContext = createContext<AuthContextValue | null>(null);

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider.');
  }
  return context;
}
