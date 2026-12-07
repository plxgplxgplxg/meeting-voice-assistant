"use client";

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import { useQueryClient } from "@tanstack/react-query";
import type { TokenPair, User } from "@/types/api";
import { AUTH_EXPIRED_EVENT, clearTokens, hasStoredSession, storeTokens } from "./api";
import { logoutRequest } from "./api/account";
import { getCurrentUser, loginRequest, registerRequest } from "./api/auth";

export type { User };

interface AuthContextType {
  user: User | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, fullName: string, password: string) => Promise<void>;
  signInWithTokens: (tokens: TokenPair) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

async function loadCurrentUser(): Promise<User | null> {
  if (!hasStoredSession()) return null;
  try {
    return await getCurrentUser();
  } catch {
    clearTokens();
    return null;
  }
}

/**
 * Hold the signed-in user and the session actions for the whole app.
 *
 * Signing out drops every cached query so the next account never sees the previous
 * account's meetings. The route guard then moves the visitor to the login page, or
 * leaves them on a meeting opened through a share link as a guest.
 *
 * @param props - Children to wrap.
 * @returns The auth context provider.
 */
export function AuthProvider({ children }: { children: React.ReactNode }) {
  const queryClient = useQueryClient();
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    setUser(await loadCurrentUser());
    setIsLoading(false);
  }, []);

  useEffect(() => {
    let active = true;
    void loadCurrentUser().then((current) => {
      if (!active) return;
      setUser(current);
      setIsLoading(false);
    });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const handleExpired = () => setUser(null);
    window.addEventListener(AUTH_EXPIRED_EVENT, handleExpired);
    return () => window.removeEventListener(AUTH_EXPIRED_EVENT, handleExpired);
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    storeTokens(await loginRequest(email, password));
    setUser(await getCurrentUser());
  }, []);

  const register = useCallback(
    async (email: string, fullName: string, password: string) => {
      const result = await registerRequest(email, fullName, password);
      storeTokens(result.tokens);
      setUser(result.user);
    },
    []
  );

  const signInWithTokens = useCallback(async (tokens: TokenPair) => {
    storeTokens(tokens);
    setUser(await getCurrentUser());
  }, []);

  const logout = useCallback(() => {
    // Sent before the tokens are dropped so the backend can end this device's session at once.
    void logoutRequest();
    clearTokens();
    queryClient.clear();
    setUser(null);
  }, [queryClient]);

  const value = useMemo<AuthContextType>(
    () => ({ user, isLoading, login, register, signInWithTokens, logout, refreshUser }),
    [user, isLoading, login, register, signInWithTokens, logout, refreshUser]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

/**
 * Read the auth context.
 *
 * @returns The current user and session actions.
 * @throws Error when used outside an AuthProvider.
 */
export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
