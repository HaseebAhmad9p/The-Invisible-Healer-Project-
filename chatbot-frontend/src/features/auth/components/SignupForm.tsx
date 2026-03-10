import { useState, type FormEvent } from "react";
import { Mail, Lock, User, Chrome, ArrowRight } from "lucide-react";
import { Button } from "@/shared/components/ui/button";
import { Input } from "@/shared/components/ui/input";
import { Checkbox } from "@/shared/components/ui/checkbox";
import { Separator } from "@/shared/components/ui/separator";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const SignupForm = () => {
  const { signUpWithPassword, signInWithGoogle, isAuthenticated } = useAuth();
  const navigate = useNavigate();

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (isAuthenticated) {
    return <Navigate to="/chat" replace />;
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!acceptedTerms) return;
    setErrorMessage(null);
    setSuccessMessage(null);
    setIsSubmitting(true);

    const { error, requiresEmailVerification } = await signUpWithPassword(name, email, password);
    setIsSubmitting(false);

    if (error) {
      setErrorMessage(error.message);
      return;
    }

    if (requiresEmailVerification) {
      setSuccessMessage("Account created. Please check your email to confirm your account before logging in.");
      return;
    }

    navigate("/chat", { replace: true });
  };

  const handleGoogleSignup = async () => {
    setErrorMessage(null);
    setSuccessMessage(null);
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
        <p className="text-caption text-[hsl(var(--text-secondary))]">Premium Healing Access</p>
        <h1 className="text-[36px] font-semibold leading-[1.15]">Get Started Now</h1>
      </div>

      <form className="space-y-3" onSubmit={handleSubmit}>
        <div className="space-y-1">
          <label className="text-label flex items-center gap-2 text-[hsl(var(--text-secondary))]">
            <User className="w-4 h-4 text-muted-foreground" />
            <span>Name</span>
          </label>
          <Input placeholder="Enter your name" value={name} onChange={(e) => setName(e.target.value)} />
        </div>

        <div className="space-y-1">
          <label className="text-label flex items-center gap-2 text-[hsl(var(--text-secondary))]">
            <Mail className="w-4 h-4 text-muted-foreground" />
            <span>Email address</span>
          </label>
          <Input type="email" placeholder="Enter your email" value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>

        <div className="space-y-1">
          <label className="text-label flex items-center gap-2 text-[hsl(var(--text-secondary))]">
            <Lock className="w-4 h-4 text-muted-foreground" />
            <span>Password</span>
          </label>
          <Input
            type="password"
            placeholder="••••••••"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </div>

        <div className="flex items-center gap-3">
          <Checkbox id="terms" checked={acceptedTerms} onCheckedChange={(value) => setAcceptedTerms(Boolean(value))} />
          <label htmlFor="terms" className="text-sm text-[hsl(var(--text-secondary))]">
            I agree to the terms & policy
          </label>
        </div>

        <Button className="w-full" type="submit" disabled={isSubmitting || !acceptedTerms}>
          <ArrowRight className="w-4 h-4 mr-2" />
          {isSubmitting ? "Creating account..." : "Signup"}
        </Button>

        {errorMessage && (
          <p className="text-xs text-red-400" role="alert">
            {errorMessage}
          </p>
        )}
        {successMessage && <p className="text-xs text-emerald-400">{successMessage}</p>}
      </form>

      <div className="space-y-3">
        <Separator />
        <div className="flex flex-col gap-2">
          <Button variant="outline" className="w-full" onClick={handleGoogleSignup} disabled={isSubmitting}>
            <Chrome className="w-4 h-4 mr-2" />
            Sign up with Google
          </Button>
        </div>
      </div>

      <p className="text-sm text-[hsl(var(--text-secondary))] text-center">
        Have an account?{" "}
        <Link to="/login" className="text-[hsl(var(--accent-100))] font-semibold hover:text-[hsl(var(--accent-200))]">
          Sign in
        </Link>
      </p>
    </div>
  );
};

export default SignupForm;
