import { useState, type FormEvent } from "react";
import { Mail, Lock, Chrome, Apple, LogIn } from "lucide-react";
import { Button } from "@/shared/components/ui/button";
import { Input } from "@/shared/components/ui/input";
import { Separator } from "@/shared/components/ui/separator";
import { Link } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

const LoginForm = () => {
  const { login, isLoading } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    await login({ email, password });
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

        <Button className="w-full" type="submit" disabled={isLoading}>
          <LogIn className="w-4 h-4 mr-2" />
          {isLoading ? "Logging in..." : "Login"}
        </Button>
      </form>

      <div className="space-y-3">
        <Separator />
        <div className="flex flex-col sm:flex-row gap-2">
          <Button variant="outline" className="w-full">
            <Chrome className="w-4 h-4 mr-2" />
            Sign in with Google
          </Button>
          <Button variant="outline" className="w-full">
            <Apple className="w-4 h-4 mr-2" />
            Sign in with Apple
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
