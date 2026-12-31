import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import type { AuthSession, Permission } from "@asr-atlas/shared-types";
import { authAdapter } from "./authAdapter";

interface AuthContextValue {
  session: AuthSession | null;
  loading: boolean;
  authError: string | null;
  login: (identifier: string, password: string, remember: boolean) => Promise<void>;
  logout: () => Promise<void>;
  requestPasswordReset: (identifier: string) => Promise<void>;
  hasPermission: (permission: Permission) => boolean;
  markSessionExpired: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

function getErrorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Authentication service is unavailable.";
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<AuthSession | null>(null);
  const [loading, setLoading] = useState(true);
  const [authError, setAuthError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    void authAdapter
      .getSession()
      .then((stored) => {
        if (active) setSession(stored);
      })
      .catch((error: unknown) => {
        if (active) setAuthError(getErrorMessage(error));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      session,
      loading,
      authError,
      login: async (identifier, password, remember) => {
        try {
          const nextSession = await authAdapter.login(identifier, password, remember);
          setSession(nextSession);
          setAuthError(null);
        } catch (error) {
          setAuthError(getErrorMessage(error));
          throw error;
        }
      },
      logout: async () => {
        await authAdapter.logout();
        setSession(null);
      },
      requestPasswordReset: async (identifier) => authAdapter.requestPasswordReset(identifier),
      hasPermission: (permission) => session?.user.permissions.includes(permission) ?? false,
      markSessionExpired: () => {
        setSession(null);
        setAuthError(
          "The API session was rejected. A documented refresh strategy is not configured.",
        );
      },
    }),
    [session, loading, authError],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within AuthProvider.");
  return context;
}
