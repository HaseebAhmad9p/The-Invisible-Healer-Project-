import { createContext, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { supabase } from "@/lib/supabase";
import type { User, Session } from "@supabase/supabase-js";
import { ADMIN_ACCESS_DENIED_MESSAGE, isAllowedAdminUserId } from "@/features/admin/utils/adminAccess";

type AuthContextType = {
  user: User | null;
  session: Session | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  logoutReason: string | null;
  clearLogoutReason: () => void;
  signIn: (email: string, password: string) => Promise<{ error: Error | null }>;
  signOut: () => Promise<void>;
};

const AuthContext = createContext<AuthContextType | undefined>(undefined);

const IDLE_TIMEOUT_MS = 20 * 60 * 1000;

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [session, setSession] = useState<Session | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [logoutReason, setLogoutReason] = useState<string | null>(null);
  const idleTimerRef = useRef<number | null>(null);

  const clearLogoutReason = () => setLogoutReason(null);

  const clearAuthState = (reason: string | null = null) => {
    setUser(null);
    setSession(null);
    setLogoutReason(reason);
  };

  const syncSession = async (nextSession: Session | null) => {
    const nextUser = nextSession?.user ?? null;

    if (!nextUser) {
      setUser(null);
      setSession(null);
      return true;
    }

    if (!isAllowedAdminUserId(nextUser.id)) {
      await supabase.auth.signOut();
      clearAuthState(ADMIN_ACCESS_DENIED_MESSAGE);
      return false;
    }

    setUser(nextUser);
    setSession(nextSession);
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
      await supabase.auth.signOut();
      setUser(null);
      setSession(null);
      setLogoutReason("Session expired (idle for 20 minutes). Please sign in again.");
    }, IDLE_TIMEOUT_MS);
  };

  useEffect(() => {
    supabase.auth
      .getSession()
      .then(async ({ data: { session } }) => {
        await syncSession(session);
        setIsLoading(false);
      })
      .catch(() => {
        clearAuthState(null);
        setIsLoading(false);
      });

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, session) => {
      void (async () => {
        await syncSession(session);
        setIsLoading(false);
      })();

      if (!session) {
        clearIdleTimer();
      }
    });

    return () => {
      subscription.unsubscribe();
      clearIdleTimer();
    };
  }, []);

  useEffect(() => {
    if (!session) {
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
  }, [session]);

  const signIn = async (email: string, password: string) => {
    setLogoutReason(null);

    const { data, error } = await supabase.auth.signInWithPassword({
      email,
      password,
    });

    const nextUser = data.user ?? data.session?.user ?? null;
    if (!error && (!nextUser || !isAllowedAdminUserId(nextUser.id))) {
      await supabase.auth.signOut();
      clearAuthState(ADMIN_ACCESS_DENIED_MESSAGE);
      return { error: new Error(ADMIN_ACCESS_DENIED_MESSAGE) };
    }

    return { error: (error as Error) ?? null };
  };

  const signOut = async () => {
    await supabase.auth.signOut();
    clearAuthState(null);
    clearIdleTimer();
  };

  const value = useMemo(
    () => ({
      user,
      session,
      isLoading,
      isAuthenticated: !!session,
      logoutReason,
      clearLogoutReason,
      signIn,
      signOut,
    }),
    [user, session, isLoading, logoutReason],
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
