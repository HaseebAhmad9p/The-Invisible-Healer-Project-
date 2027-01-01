import { useState, type FormEvent } from "react";
import { Mail, Lock, Chrome, LogIn } from "lucide-react";
import { Button } from "@/shared/components/ui/button";
import { Input } from "@/shared/components/ui/input";
import { Separator } from "@/shared/components/ui/separator";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const LoginForm = () => {
  const { signInWithPassword, signInWithGoogle, isAuthenticated, user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: { pathname: string } })?.from?.pathname || "/chat";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (isAuthenticated && !user?.is_guest) {
    return <Navigate to={from} replace />;
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setErrorMessage(null);
    setIsSubmitting(true);
    const { error } = await signInWithPassword(email, password);
    setIsSubmitting(false);

    if (error) {
      setErrorMessage(error.message);
      return;
    }

    navigate(from, { replace: true });
  };

  const handleGoogleSignIn = async () => {
    setErrorMessage(null);
    setIsSubmitting(true);
    const { error } = await signInWithGoogle();
    setIsSubmitting(false);
    if (error) {
      setErrorMessage(error.message);
    }
  };

  return (
    <div className="w-full max-w-md space-y-8 animate-fade-in card-premium">
      <div className="space-y-2">
        <p className="text-caption text-[hsl(var(--text-secondary))]">Welcome back</p>
        <h1 className="text-[36px] font-semibold leading-[1.15]">Login to continue</h1>
      </div>

      <form className="space-y-3" onSubmit={handleSubmit}>
        <div className="space-y-1">
          <label className="text-label flex items-center gap-2 text-[hsl(var(--text-secondary))]">
            <Mail className="w-4 h-4 text-muted-foreground" />
            <span>Email</span>
          </label>
          <Input type="email" placeholder="you@example.com" value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>

        <div className="space-y-1">
          <div className="flex items-center justify-between">
            <label className="text-label flex items-center gap-2 text-[hsl(var(--text-secondary))]">
              <Lock className="w-4 h-4 text-muted-foreground" />
              <span>Password</span>
            </label>
            <Link
              to="/forgot-password"
              className="text-xs text-[hsl(var(--accent-100))] hover:text-[hsl(var(--accent-200))]"
            >
              Forgot password?
            </Link>
          </div>
          <Input
            type="password"
            placeholder="••••••••"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </div>

        <Button className="w-full" type="submit" disabled={isSubmitting}>
          <LogIn className="w-4 h-4 mr-2" />
          {isSubmitting ? "Logging in..." : "Login"}
        </Button>

        {errorMessage && (
          <p className="text-xs text-red-400" role="alert">
            {errorMessage}
          </p>
        )}
      </form>

      <div className="space-y-3">
        <Separator />
        <div className="flex flex-col gap-2">
          <Button variant="outline" className="w-full" onClick={handleGoogleSignIn} disabled={isSubmitting}>
            <Chrome className="w-4 h-4 mr-2" />
            Sign in with Google
          </Button>
        </div>
      </div>

      <p className="text-sm text-[hsl(var(--text-secondary))] text-center">
        New here?{" "}
        <Link to="/signup" className="text-[hsl(var(--accent-100))] font-semibold hover:text-[hsl(var(--accent-200))]">
          Create an account
        </Link>
      </p>
    </div>
  );
};

export default LoginForm;
