import { createContext, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { authApi, type AuthUser } from "@/features/auth/api/authApi";
import { ADMIN_ACCESS_DENIED_MESSAGE, isAllowedAdminUserId } from "@/features/admin/utils/adminAccess";

type AuthContextType = {
  user: AuthUser | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  logoutReason: string | null;
  clearLogoutReason: () => void;
  signIn: (email: string, password: string) => Promise<{ error: Error | null }>;
  signInWithGoogle: (next?: string) => Promise<{ error: Error | null }>;
  signOut: () => Promise<void>;
};

const AuthContext = createContext<AuthContextType | undefined>(undefined);

const IDLE_TIMEOUT_MS = 20 * 60 * 1000;

const toError = (error: unknown, fallback: string) => {
  if (error instanceof Error) return error;
  if (error && typeof error === "object" && "message" in error) {
    const message = (error as { message?: unknown }).message;
    if (typeof message === "string" && message.trim()) {
      return new Error(message);
    }
  }
  return new Error(fallback);
};

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [logoutReason, setLogoutReason] = useState<string | null>(null);
  const idleTimerRef = useRef<number | null>(null);

  const clearLogoutReason = () => setLogoutReason(null);

  const clearAuthState = (reason: string | null = null) => {
    setUser(null);
    setLogoutReason(reason);
  };

  const syncUser = (nextUser: AuthUser | null) => {
    if (!nextUser) {
      clearAuthState(null);
      return false;
    }

    if (!isAllowedAdminUserId(nextUser.id)) {
      clearAuthState(ADMIN_ACCESS_DENIED_MESSAGE);
      return false;
    }

    setUser(nextUser);
    setLogoutReason(null);
    return true;
  };

  const clearIdleTimer = () => {
    if (idleTimerRef.current) {
      window.clearTimeout(idleTimerRef.current);
      idleTimerRef.current = null;
    }
  };

  const scheduleIdleLogout = () => {
    clearIdleTimer();
    idleTimerRef.current = window.setTimeout(async () => {
      await signOut();
      setLogoutReason("Session expired (idle for 20 minutes). Please sign in again.");
    }, IDLE_TIMEOUT_MS);
  };

  useEffect(() => {
    let mounted = true;
    authApi
      .me()
      .then((response) => {
        if (!mounted) return;
        syncUser(response.user);
      })
      .catch(() => {
        if (!mounted) return;
        clearAuthState(null);
      })
      .finally(() => {
        if (!mounted) return;
        setIsLoading(false);
      });

    return () => {
      mounted = false;
      clearIdleTimer();
    };
  }, []);

  useEffect(() => {
    if (!user) {
      clearIdleTimer();
      return;
    }

    scheduleIdleLogout();

    const onActivity = () => {
      scheduleIdleLogout();
    };

    const events: (keyof WindowEventMap)[] = [
      "mousemove",
      "mousedown",
      "keydown",
      "scroll",
      "touchstart",
      "click",
    ];

    events.forEach((evt) => window.addEventListener(evt, onActivity, { passive: true }));

    return () => {
      events.forEach((evt) => window.removeEventListener(evt, onActivity));
      clearIdleTimer();
    };
  }, [user]);

  const signIn = async (email: string, password: string) => {
    setLogoutReason(null);
    try {
      const response = await authApi.loginUser({ email, password });
      if (!syncUser(response.user)) {
        await authApi.logout().catch(() => undefined);
        return { error: new Error(ADMIN_ACCESS_DENIED_MESSAGE) };
      }
      return { error: null };
    } catch (error) {
      return { error: toError(error, "Sign in failed") };
    }
  };

  const signInWithGoogle = async (next?: string) => {
    try {
      const redirectTo = next ?? `${window.location.origin}/dashboard`;
      window.location.assign(authApi.getGoogleStartUrl(redirectTo));
      return { error: null };
    } catch (error) {
      return { error: toError(error, "Google sign-in failed") };
    }
  };

  const signOut = async () => {
    await authApi.logout().catch(() => undefined);
    clearAuthState(null);
    clearIdleTimer();
  };

  const value = useMemo(
    () => ({
      user,
      isLoading,
      isAuthenticated: !!user,
      logoutReason,
      clearLogoutReason,
      signIn,
      signInWithGoogle,
      signOut,
    }),
    [user, isLoading, logoutReason],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
