import { createContext, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { supabase } from "@/lib/supabase";
import type { User, Session } from "@supabase/supabase-js";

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

// 20 minutes
const IDLE_TIMEOUT_MS = 20 * 60 * 1000;

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [session, setSession] = useState<Session | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Used to show "Session expired" on login screen
  const [logoutReason, setLogoutReason] = useState<string | null>(null);

  // Idle timer refs
  const idleTimerRef = useRef<number | null>(null);

  const clearLogoutReason = () => setLogoutReason(null);

  const clearIdleTimer = () => {
    if (idleTimerRef.current) {
      window.clearTimeout(idleTimerRef.current);
      idleTimerRef.current = null;
    }
  };

  const scheduleIdleLogout = () => {
    clearIdleTimer();
    idleTimerRef.current = window.setTimeout(async () => {
      // Auto logout after idle timeout
      await supabase.auth.signOut();
      setUser(null);
      setSession(null);
      setLogoutReason("Session expired (idle for 20 minutes). Please sign in again.");
    }, IDLE_TIMEOUT_MS);
  };

  useEffect(() => {
    // Get initial session
    supabase.auth
      .getSession()
      .then(({ data: { session } }) => {
        setSession(session);
        setUser(session?.user ?? null);
        setIsLoading(false);
      })
      .catch(() => {
        setSession(null);
        setUser(null);
        setIsLoading(false);
      });

    // Listen for auth changes
    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, session) => {
      setSession(session);
      setUser(session?.user ?? null);
      setIsLoading(false);

      // If user signed out (token invalid / server side revoked / etc.)
      if (!session) {
        clearIdleTimer();
      }
    });

    return () => {
      subscription.unsubscribe();
      clearIdleTimer();
    };
  }, []);

  // Idle logout listeners (only when authenticated)
  useEffect(() => {
    if (!session) {
      clearIdleTimer();
      return;
    }

    // Start idle timer as soon as session exists
    scheduleIdleLogout();

    const onActivity = () => {
      // reset timer on any activity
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
    // IMPORTANT: session is the switch to turn this on/off
  }, [session]);

  const signIn = async (email: string, password: string) => {
    // Clear previous session-expired messages when user tries again
    setLogoutReason(null);

    const { error } = await supabase.auth.signInWithPassword({
      email,
      password,
    });

    return { error: (error as Error) ?? null };
  };

  const signOut = async () => {
    await supabase.auth.signOut();
    setUser(null);
    setSession(null);
    setLogoutReason(null);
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
    [user, session, isLoading, logoutReason]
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
