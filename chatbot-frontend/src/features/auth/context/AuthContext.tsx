import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { authApi, type AuthUser } from "@/features/auth/api/authApi";

type SignUpResult = {
  error: Error | null;
  requiresEmailVerification: boolean;
};

type AuthContextType = {
  user: AuthUser | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  signInWithPassword: (email: string, password: string) => Promise<{ error: Error | null }>;
  signUpWithPassword: (name: string, email: string, password: string) => Promise<SignUpResult>;
  signInWithGoogle: () => Promise<{ error: Error | null }>;
  signOut: () => Promise<void>;
  refreshUser: () => Promise<void>;
  startGuest: () => Promise<void>;
  resendEmailVerification: () => Promise<{ error: Error | null; message?: string; debugUrl?: string | null }>;
};

const AuthContext = createContext<AuthContextType | undefined>(undefined);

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
  const guestRequest = useRef<Promise<void> | null>(null);

  const startGuest = useCallback(() => {
    if (!guestRequest.current) {
      guestRequest.current = authApi.startGuest()
        .then(({ user: guest }) => { setUser(guest); })
        .finally(() => { guestRequest.current = null; });
    }
    return guestRequest.current;
  }, []);

  const refreshUser = useCallback(async () => {
    const response = await authApi.me();
    setUser(response.user);
  }, []);

  useEffect(() => {
    let mounted = true;
    refreshUser()
      .then(() => {
        if (!mounted) return;
      })
      .catch(() => {
        if (!mounted) return;
        setUser(null);
      })
      .finally(() => {
        if (!mounted) return;
        setIsLoading(false);
      });

    return () => {
      mounted = false;
    };
  }, [refreshUser]);

  const signInWithPassword = async (email: string, password: string) => {
    try {
      const response = await authApi.login({ email, password });
      setUser(response.user);
      return { error: null };
    } catch (error) {
      return { error: toError(error, "Login failed") };
    }
  };

  const signUpWithPassword = async (name: string, email: string, password: string): Promise<SignUpResult> => {
    try {
      const response = await authApi.register({ name, email, password });
      setUser(response.user);
      return { error: null, requiresEmailVerification: false };
    } catch (error) {
      return {
        error: toError(error, "Signup failed"),
        requiresEmailVerification: false,
      };
    }
  };

  const signInWithGoogle = async () => {
    try {
      const next = `${window.location.origin}/chat`;
      window.location.assign(authApi.getGoogleStartUrl(next));
      return { error: null };
    } catch (error) {
      return { error: toError(error, "Google sign-in failed") };
    }
  };

  const signOut = async () => {
    try {
      await authApi.logout();
    } catch {
      // Ignore and still clear local auth state.
    }
    setUser(null);
  };

  const resendEmailVerification = useCallback(async () => {
    try {
      const response = await authApi.resendEmailVerification();
      return {
        error: null,
        message: response.message,
        debugUrl: response.debug_url ?? null,
      };
    } catch (error) {
      return { error: toError(error, "Failed to resend verification email.") };
    }
  }, []);

  const value = useMemo(
    () => ({
      user,
      isLoading,
      isAuthenticated: !!user,
      signInWithPassword,
      signUpWithPassword,
      signInWithGoogle,
      signOut,
      refreshUser,
      startGuest,
      resendEmailVerification,
    }),
    [user, isLoading, refreshUser, startGuest, resendEmailVerification],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
