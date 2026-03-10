import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { Mail, ArrowRight } from "lucide-react";
import { Input } from "@/shared/components/ui/input";
import { Button } from "@/shared/components/ui/button";
import { authApi } from "@/features/auth/api/authApi";

const ForgotPasswordForm = () => {
  const [email, setEmail] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [debugUrl, setDebugUrl] = useState<string | null>(null);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setErrorMessage(null);
    setSuccessMessage(null);
    setDebugUrl(null);
    setIsSubmitting(true);

    try {
      const response = await authApi.forgotPassword({ email });
      setSuccessMessage(response.message || "If the account exists, a reset link has been sent.");
      setDebugUrl(response.debug_url ?? null);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Failed to request password reset.";
      setErrorMessage(message);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="w-full max-w-md space-y-8 animate-fade-in card-premium">
      <div className="space-y-2">
        <p className="text-caption text-[hsl(var(--text-secondary))]">Account recovery</p>
        <h1 className="text-[36px] font-semibold leading-[1.15]">Reset your password</h1>
      </div>

      <form className="space-y-3" onSubmit={handleSubmit}>
        <div className="space-y-1">
          <label className="text-label flex items-center gap-2 text-[hsl(var(--text-secondary))]">
            <Mail className="w-4 h-4 text-muted-foreground" />
            <span>Email</span>
          </label>
          <Input
            type="email"
            placeholder="you@example.com"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
        </div>

        <Button className="w-full" type="submit" disabled={isSubmitting}>
          <ArrowRight className="w-4 h-4 mr-2" />
          {isSubmitting ? "Requesting..." : "Send reset link"}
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
      {debugUrl && (
        <p className="text-xs text-[hsl(var(--text-secondary))] break-all">
          Dev reset link:{" "}
          <a className="text-[hsl(var(--accent-100))]" href={debugUrl}>
            {debugUrl}
          </a>
        </p>
      )}

      <p className="text-sm text-[hsl(var(--text-secondary))] text-center">
        Remembered your password?{" "}
        <Link to="/login" className="text-[hsl(var(--accent-100))] font-semibold hover:text-[hsl(var(--accent-200))]">
          Back to login
        </Link>
      </p>
    </div>
  );
};

export default ForgotPasswordForm;
