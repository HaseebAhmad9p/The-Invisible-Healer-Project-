import { useCallback, useEffect, useState } from "react";
import { Monitor, Moon, Palette, ShieldAlert, Sun, User } from "lucide-react";
import { Button } from "@/shared/components/ui/button";
import { Input } from "@/shared/components/ui/input";
import { RadioGroup, RadioGroupItem } from "@/shared/components/ui/radio-group";
import { cn } from "@/lib/utils";
import type { ThemePreference } from "@/theme/useTheme";
import { useSettings } from "../hooks/useSettings";
import { useAuth } from "@/features/auth/context/AuthContext";
import { authApi, type AuthSecurityAlertItem, type AuthSessionItem } from "@/features/auth/api/authApi";

const formatDateTime = (value: string | null) => {
  if (!value) return "Unknown";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
};

const getTextMetadata = (metadata: Record<string, unknown>, key: string) => {
  const value = metadata[key];
  return typeof value === "string" && value.trim() ? value : null;
};

const getNumberMetadata = (metadata: Record<string, unknown>, key: string) => {
  const value = metadata[key];
  return typeof value === "number" && Number.isFinite(value) ? value : null;
};

const alertSummary = (alert: AuthSecurityAlertItem) => {
  const failCount = getNumberMetadata(alert.metadata, "fail_count");
  const provider = getTextMetadata(alert.metadata, "provider");

  if (alert.event === "SECURITY_ALERT_LOGIN_FAIL_BURST_IP") {
    return `${failCount ?? "Multiple"} failed sign-in attempts from one IP${provider ? ` (${provider})` : ""}.`;
  }

  if (alert.event === "SECURITY_ALERT_LOGIN_FAIL_BURST_ACCOUNT") {
    return `${failCount ?? "Multiple"} failed sign-in attempts against this account${provider ? ` (${provider})` : ""}.`;
  }

  return "Security anomaly detected.";
};

const SettingsForm = () => {
  const { theme, setTheme, savePreferences } = useSettings();
  const { user, resendEmailVerification } = useAuth();

  const [verificationMessage, setVerificationMessage] = useState<string | null>(null);
  const [verificationError, setVerificationError] = useState<string | null>(null);
  const [isResendingVerification, setIsResendingVerification] = useState(false);

  const [sessions, setSessions] = useState<AuthSessionItem[]>([]);
  const [isLoadingSessions, setIsLoadingSessions] = useState(true);
  const [sessionError, setSessionError] = useState<string | null>(null);
  const [sessionActionError, setSessionActionError] = useState<string | null>(null);
  const [isRevokingOthers, setIsRevokingOthers] = useState(false);
  const [securityAlerts, setSecurityAlerts] = useState<AuthSecurityAlertItem[]>([]);
  const [isLoadingAlerts, setIsLoadingAlerts] = useState(true);
  const [alertError, setAlertError] = useState<string | null>(null);

  const themeOptions: Array<{
    value: ThemePreference;
    label: string;
    description: string;
    icon: typeof Sun;
  }> = [
    {
      value: "system",
      label: "System",
      description: "Follow your device setting.",
      icon: Monitor,
    },
    {
      value: "light",
      label: "Light",
      description: "Bright, clean surfaces.",
      icon: Sun,
    },
    {
      value: "dark",
      label: "Dark",
      description: "Dim, focused contrast.",
      icon: Moon,
    },
  ];

  const loadSessions = useCallback(async () => {
    setIsLoadingSessions(true);
    setSessionError(null);
    try {
      const response = await authApi.listSessions();
      setSessions(response.sessions || []);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Failed to load sessions.";
      setSessionError(message);
      setSessions([]);
    } finally {
      setIsLoadingSessions(false);
    }
  }, []);

  const loadSecurityAlerts = useCallback(async () => {
    setIsLoadingAlerts(true);
    setAlertError(null);
    try {
      const response = await authApi.listSecurityAlerts();
      setSecurityAlerts(response.alerts || []);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Failed to load security alerts.";
      setAlertError(message);
      setSecurityAlerts([]);
    } finally {
      setIsLoadingAlerts(false);
    }
  }, []);

  useEffect(() => {
    void loadSessions();
    void loadSecurityAlerts();
  }, [loadSecurityAlerts, loadSessions]);

  const handleResendVerification = async () => {
    setVerificationError(null);
    setVerificationMessage(null);
    setIsResendingVerification(true);
    const result = await resendEmailVerification();
    setIsResendingVerification(false);
    if (result.error) {
      setVerificationError(result.error.message);
      return;
    }
    setVerificationMessage(result.message || "Verification link generated.");
    if (result.debugUrl) {
      setVerificationMessage(`${result.message || "Verification link generated."} (Dev URL available below)`);
    }
  };

  const handleRevokeSession = async (sessionId: string) => {
    setSessionActionError(null);
    try {
      await authApi.revokeSessionById(sessionId);
      await loadSessions();
    } catch (error) {
      const message = error instanceof Error ? error.message : "Failed to revoke session.";
      setSessionActionError(message);
    }
  };

  const handleRevokeOthers = async () => {
    setSessionActionError(null);
    setIsRevokingOthers(true);
    try {
      await authApi.revokeOtherSessions();
      await loadSessions();
    } catch (error) {
      const message = error instanceof Error ? error.message : "Failed to revoke other sessions.";
      setSessionActionError(message);
    } finally {
      setIsRevokingOthers(false);
    }
  };

  return (
    <main className="container mx-auto px-6 py-12">
      <div className="max-w-4xl mx-auto">
        <div className="mb-8 animate-fade-in">
          <h2 className="text-[36px] font-semibold leading-[1.15] mb-2 text-[hsl(var(--text-primary))]">Your Settings</h2>
          <p className="text-sm text-[hsl(var(--text-secondary))]">Tune the experience and secure your account</p>
        </div>

        <div className="card-premium p-6 mb-8 animate-fade-in">
          <div className="flex items-center gap-4 mb-6">
            <div className="w-24 h-24 rounded-full bg-gradient-to-br from-accent/20 to-secondary/20 flex items-center justify-center">
              <User className="w-12 h-12 text-accent" />
            </div>
            <div className="flex-1">
              <h3 className="text-[20px] font-semibold text-[hsl(var(--text-primary))] mb-1">
                {user?.name || "Wellness Seeker"}
              </h3>
              <p className="text-sm text-[hsl(var(--text-secondary))]">{user?.email || "No email set"}</p>
            </div>
          </div>
        </div>

        <div className="space-y-6">
          <div className="card-premium p-6 animate-fade-in" style={{ animationDelay: "0.1s" }}>
            <h3 className="flex items-center gap-2 text-[20px] font-semibold text-[hsl(var(--text-primary))] mb-4">
              <User className="w-5 h-5 text-accent" />
              <span>Account</span>
            </h3>
            <div className="space-y-4">
              <div>
                <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Full Name</label>
                <Input value={user?.name || ""} readOnly />
              </div>
              <div>
                <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Email</label>
                <Input type="email" value={user?.email || ""} readOnly />
              </div>
              <div className="rounded-xl border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-2))] p-4">
                <p className="text-sm text-[hsl(var(--text-primary))]">
                  Email verification:{" "}
                  <span className={user?.email_verified ? "text-emerald-400" : "text-amber-400"}>
                    {user?.email_verified ? "Verified" : "Not verified"}
                  </span>
                </p>
                {!user?.email_verified && (
                  <div className="mt-3 space-y-2">
                    <Button size="sm" variant="outline" onClick={handleResendVerification} disabled={isResendingVerification}>
                      {isResendingVerification ? "Sending..." : "Resend verification"}
                    </Button>
                    {verificationError && <p className="text-xs text-red-400">{verificationError}</p>}
                    {verificationMessage && <p className="text-xs text-emerald-400">{verificationMessage}</p>}
                  </div>
                )}
              </div>
            </div>
          </div>

          <div className="card-premium p-6 space-y-6 animate-fade-in" style={{ animationDelay: "0.2s" }}>
            <h3 className="flex items-center gap-2 text-[20px] font-semibold text-[hsl(var(--text-primary))]">
              <Palette className="w-5 h-5 text-accent" />
              <span>Appearance</span>
            </h3>

            <div className="space-y-3">
              <div className="flex items-center gap-2">
                <Monitor className="w-4 h-4 text-accent" />
                <div>
                  <p className="font-medium text-[hsl(var(--text-primary))]">Theme</p>
                  <p className="text-sm text-[hsl(var(--text-secondary))]">
                    Choose light, dark, or follow your system.
                  </p>
                </div>
              </div>
              <RadioGroup
                value={theme}
                onValueChange={(value) => setTheme(value as ThemePreference)}
                className="grid gap-3 sm:grid-cols-3"
              >
                {themeOptions.map((option) => {
                  const isActive = theme === option.value;
                  const Icon = option.icon;
                  return (
                    <label
                      key={option.value}
                      className={cn(
                        "flex cursor-pointer items-start gap-3 rounded-[12px] border p-4 transition-colors",
                        isActive
                          ? "border-[hsl(var(--brand-primary))] bg-[hsl(var(--surface))]"
                          : "border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-2))] hover:bg-[hsl(var(--surface))]",
                      )}
                    >
                      <RadioGroupItem value={option.value} className="mt-1" />
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <Icon className="h-4 w-4 text-[hsl(var(--text-secondary))]" />
                          <p className="font-medium text-[hsl(var(--text-primary))]">{option.label}</p>
                        </div>
                        <p className="text-xs text-[hsl(var(--text-secondary))]">{option.description}</p>
                      </div>
                    </label>
                  );
                })}
              </RadioGroup>
            </div>
          </div>

          <div className="card-premium p-6 animate-fade-in" style={{ animationDelay: "0.3s" }}>
            <div className="flex items-center justify-between gap-3 mb-4">
              <h3 className="text-[20px] font-semibold text-[hsl(var(--text-primary))]">Active Sessions</h3>
              <Button size="sm" variant="outline" onClick={handleRevokeOthers} disabled={isRevokingOthers}>
                {isRevokingOthers ? "Revoking..." : "Revoke other sessions"}
              </Button>
            </div>
            {sessionError && <p className="text-xs text-red-400 mb-3">{sessionError}</p>}
            {sessionActionError && <p className="text-xs text-red-400 mb-3">{sessionActionError}</p>}
            {isLoadingSessions ? (
              <p className="text-sm text-[hsl(var(--text-secondary))]">Loading sessions...</p>
            ) : sessions.length === 0 ? (
              <p className="text-sm text-[hsl(var(--text-secondary))]">No active sessions found.</p>
            ) : (
              <div className="space-y-3">
                {sessions.map((session) => (
                  <div
                    key={session.id}
                    className="rounded-xl border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-2))] p-3 flex items-start justify-between gap-3"
                  >
                    <div>
                      <p className="text-sm text-[hsl(var(--text-primary))]">
                        {session.is_current ? "Current device" : "Active session"}
                      </p>
                      <p className="text-xs text-[hsl(var(--text-secondary))]">Created: {formatDateTime(session.created_at)}</p>
                      <p className="text-xs text-[hsl(var(--text-secondary))]">Expires: {formatDateTime(session.expires_at)}</p>
                      {session.ip && <p className="text-xs text-[hsl(var(--text-tertiary))]">IP: {session.ip}</p>}
                    </div>
                    {!session.is_current && (
                      <Button size="sm" variant="destructive" onClick={() => void handleRevokeSession(session.id)}>
                        Revoke
                      </Button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="card-premium p-6 animate-fade-in" style={{ animationDelay: "0.35s" }}>
            <div className="flex items-center gap-2 mb-4">
              <ShieldAlert className="w-5 h-5 text-amber-400" />
              <h3 className="text-[20px] font-semibold text-[hsl(var(--text-primary))]">Security Alerts</h3>
            </div>
            {alertError && <p className="text-xs text-red-400 mb-3">{alertError}</p>}
            {isLoadingAlerts ? (
              <p className="text-sm text-[hsl(var(--text-secondary))]">Loading alerts...</p>
            ) : securityAlerts.length === 0 ? (
              <p className="text-sm text-[hsl(var(--text-secondary))]">No recent account security alerts.</p>
            ) : (
              <div className="space-y-3">
                {securityAlerts.map((alert) => {
                  const ip = getTextMetadata(alert.metadata, "ip");
                  return (
                    <div
                      key={alert.id}
                      className="rounded-xl border border-amber-500/20 bg-amber-500/5 p-3"
                    >
                      <p className="text-sm text-[hsl(var(--text-primary))]">{alertSummary(alert)}</p>
                      <p className="text-xs text-[hsl(var(--text-secondary))]">Detected: {formatDateTime(alert.created_at)}</p>
                      {ip && <p className="text-xs text-[hsl(var(--text-tertiary))]">IP: {ip}</p>}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        <div className="mt-8 flex justify-end animate-fade-in" style={{ animationDelay: "0.4s" }}>
          <Button className="px-8" onClick={savePreferences}>
            Save Changes
          </Button>
        </div>
      </div>
    </main>
  );
};

export default SettingsForm;
