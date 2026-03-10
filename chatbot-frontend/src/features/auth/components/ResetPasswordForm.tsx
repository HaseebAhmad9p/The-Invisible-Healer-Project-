import { useMemo, useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { Lock, ArrowRight } from "lucide-react";
import { Input } from "@/shared/components/ui/input";
import { Button } from "@/shared/components/ui/button";
import { authApi } from "@/features/auth/api/authApi";
import { useAuth } from "@/features/auth/context/AuthContext";

const ResetPasswordForm = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const token = useMemo(() => (searchParams.get("token") || "").trim(), [searchParams]);
  const { refreshUser } = useAuth();

  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setErrorMessage(null);
    setSuccessMessage(null);

    if (!token) {
      setErrorMessage("Missing reset token.");
      return;
    }
    if (!password || password.length < 8) {
      setErrorMessage("Password must be at least 8 characters.");
      return;
    }
    if (password !== confirmPassword) {
      setErrorMessage("Passwords do not match.");
      return;
    }

    setIsSubmitting(true);
    try {
      await authApi.resetPassword({ token, new_password: password });
      await refreshUser();
      setSuccessMessage("Password reset complete. Redirecting to chat...");
      window.setTimeout(() => {
        navigate("/chat", { replace: true });
      }, 900);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Failed to reset password.";
      setErrorMessage(message);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="w-full max-w-md space-y-8 animate-fade-in card-premium">
      <div className="space-y-2">
        <p className="text-caption text-[hsl(var(--text-secondary))]">Account recovery</p>
        <h1 className="text-[36px] font-semibold leading-[1.15]">Set a new password</h1>
      </div>

      <form className="space-y-3" onSubmit={handleSubmit}>
        <div className="space-y-1">
          <label className="text-label flex items-center gap-2 text-[hsl(var(--text-secondary))]">
            <Lock className="w-4 h-4 text-muted-foreground" />
            <span>New password</span>
          </label>
          <Input
            type="password"
            placeholder="••••••••"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
          />
        </div>
        <div className="space-y-1">
          <label className="text-label flex items-center gap-2 text-[hsl(var(--text-secondary))]">
            <Lock className="w-4 h-4 text-muted-foreground" />
            <span>Confirm password</span>
          </label>
          <Input
            type="password"
            placeholder="••••••••"
            value={confirmPassword}
            onChange={(event) => setConfirmPassword(event.target.value)}
            required
          />
        </div>

        <Button className="w-full" type="submit" disabled={isSubmitting}>
          <ArrowRight className="w-4 h-4 mr-2" />
          {isSubmitting ? "Resetting..." : "Reset password"}
        </Button>
      </form>

      {errorMessage && (
        <p className="text-xs text-red-400" role="alert">
          {errorMessage}
        </p>
      )}
      {successMessage && (
        <p className="text-xs text-emerald-400">
          {successMessage}
        </p>
      )}

      <p className="text-sm text-[hsl(var(--text-secondary))] text-center">
        Return to{" "}
        <Link to="/login" className="text-[hsl(var(--accent-100))] font-semibold hover:text-[hsl(var(--accent-200))]">
          login
        </Link>
      </p>
    </div>
  );
};

export default ResetPasswordForm;
