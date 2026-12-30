import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';
import { api, configureAuthBridge, refreshSession, setAccessToken } from '../../api/client';
import type { AuthResponse, MeResponse } from '../../api/types';
import {
  AuthContext,
  type AuthContextValue,
  type AuthStatus,
  type ChangePasswordInput,
  type LoginInput,
  type RegisterInput,
} from './auth-context';

/**
 * Owns the in-memory access token lifecycle and the authenticated user profile.
 * On mount it exchanges the HttpOnly refresh cookie (if any) for an access token,
 * then loads `GET /auth/me` for roles and permissions.
 */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<AuthStatus>('loading');
  const [user, setUser] = useState<MeResponse | null>(null);

  const clearSession = useCallback(() => {
    setAccessToken(null);
    setUser(null);
    setStatus('anonymous');
  }, []);

  const applySession = useCallback(async (session: AuthResponse): Promise<MeResponse> => {
    setAccessToken(session.access_token);
    try {
      const me = await api.get<MeResponse>('/auth/me');
      setUser(me);
      setStatus('authenticated');
      return me;
    } catch (error) {
      setAccessToken(null);
      setUser(null);
      setStatus('anonymous');
      throw error;
    }
  }, []);

  useEffect(() => {
    configureAuthBridge({ onExpired: clearSession });
    return () => configureAuthBridge({});
  }, [clearSession]);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      const session = await refreshSession();
      if (cancelled) return;
      if (!session) {
        setStatus('anonymous');
        return;
      }
      try {
        const me = await api.get<MeResponse>('/auth/me');
        if (cancelled) return;
        setUser(me);
        setStatus('authenticated');
      } catch {
        if (cancelled) return;
        setAccessToken(null);
        setUser(null);
        setStatus('anonymous');
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const login = useCallback(
    async (input: LoginInput): Promise<MeResponse> => {
      const session = await api.post<AuthResponse>('/auth/login', input, {
        skipAuthRefresh: true,
      });
      return applySession(session);
    },
    [applySession],
  );

  const register = useCallback(
    async (input: RegisterInput): Promise<MeResponse> => {
      const mobile = input.mobile?.trim();
      const payload = {
        email: input.email,
        full_name: input.full_name,
        password: input.password,
        ...(mobile ? { mobile } : {}),
      };
      const session = await api.post<AuthResponse>('/auth/register', payload, {
        skipAuthRefresh: true,
      });
      return applySession(session);
    },
    [applySession],
  );

  const logout = useCallback(async (): Promise<void> => {
    try {
      await api.post<void>('/auth/logout', undefined, { skipAuthRefresh: true });
    } catch {
      // The local session is cleared even if the server could not be reached.
    }
    clearSession();
  }, [clearSession]);

  const reloadUser = useCallback(async (): Promise<void> => {
    setUser(await api.get<MeResponse>('/auth/me'));
  }, []);

  const changePassword = useCallback(
    async (input: ChangePasswordInput): Promise<MeResponse> => {
      const session = await api.post<AuthResponse>('/auth/change-password', input);
      return applySession(session);
    },
    [applySession],
  );

  const value = useMemo<AuthContextValue>(
    () => ({ status, user, login, register, logout, reloadUser, changePassword }),
    [status, user, login, register, logout, reloadUser, changePassword],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
