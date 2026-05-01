import { useEffect, useState } from "react";
import { useNavigate, useLocation, Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { Button } from "@/shared/components/ui/button";
import { Input } from "@/shared/components/ui/input";
import { Label } from "@/shared/components/ui/label";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import { Chrome, Loader2, Sparkles } from "lucide-react";
import { useToast } from "@/shared/components/ui/use-toast";
import { ADMIN_ACCESS_DENIED_MESSAGE } from "@/features/admin/utils/adminAccess";

export function LoginPage() {
  const [isLogin, setIsLogin] = useState(true);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const { toast } = useToast();

  const { signIn, signInWithGoogle, isAuthenticated, isLoading, clearLogoutReason } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const from = (location.state as { from?: { pathname: string } })?.from?.pathname || "/dashboard";
  const reason = (location.state as { reason?: string })?.reason;
  const isAccessDenied = (message: string | null | undefined) =>
    (message ?? "").toLowerCase().includes("admin access");

  useEffect(() => {
    if (reason) {
      toast({
        variant: "destructive",
        title: isAccessDenied(reason) ? "Access denied" : "Session ended",
        description: reason,
      });

      // clear stored reason in context (so it doesn't keep showing)
      clearLogoutReason();

      // also clear navigation state reason (optional)
      navigate(location.pathname, { replace: true, state: { from: { pathname: from } } });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [reason]);

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  if (isAuthenticated) {
    return <Navigate to={from} replace />;
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);

    if (isLogin) {
      const { error } = await signIn(email, password);
      if (error) {
        toast({
          variant: "destructive",
          title: error.message === ADMIN_ACCESS_DENIED_MESSAGE ? "Access denied" : "Sign in failed",
          description: error.message,
        });
      } else {
        navigate(from, { replace: true });
      }
    } else {
      toast({
        title: "Signup not configured",
        description: "Please contact an administrator to create your account.",
      });
    }

    setSubmitting(false);
  };

  const handleGoogleSignIn = async () => {
    setSubmitting(true);
    const { error } = await signInWithGoogle(`${window.location.origin}${from}`);
    if (error) {
      toast({
        variant: "destructive",
        title: "Google sign in failed",
        description: error.message,
      });
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-background p-4">
      <Card className="w-full max-w-md">
        <CardHeader className="text-center space-y-4">
          <div className="mx-auto w-12 h-12 rounded-xl gold-gradient flex items-center justify-center">
            <Sparkles className="w-6 h-6 text-primary-foreground" />
          </div>
          <div>
            <CardTitle className="text-2xl">{isLogin ? "Sign in to Admin" : "Create an Account"}</CardTitle>
            <CardDescription>The Invisible Healer Administration</CardDescription>
          </div>
        </CardHeader>

        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            {!isLogin && (
              <div className="space-y-2">
                <Label htmlFor="fullName">Full Name</Label>
                <Input
                  id="fullName"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Your name"
                  disabled={submitting}
                />
              </div>
            )}

            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="admin@example.com"
                required
                disabled={submitting}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="password">Password</Label>
              <Input
                id="password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                required
                minLength={6}
                disabled={submitting}
              />
            </div>

            <Button type="submit" className="w-full gold-gradient text-primary-foreground" disabled={submitting}>
              {submitting && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
              {isLogin ? "Sign In" : "Create Account"}
            </Button>
          </form>

          {isLogin && (
            <Button type="button" variant="outline" className="mt-3 w-full" onClick={handleGoogleSignIn} disabled={submitting}>
              <Chrome className="w-4 h-4 mr-2" />
              Sign in with Google
            </Button>
          )}

          <div className="mt-4 text-center text-sm">
            <button type="button" onClick={() => setIsLogin(!isLogin)} className="text-primary hover:underline">
              {isLogin ? "Don't have an account? Sign up" : "Already have an account? Sign in"}
            </button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
