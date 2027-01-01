import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Loader2 } from "lucide-react";
import { useAuth } from "@/features/auth/context/AuthContext";
import { Button } from "@/shared/components/ui/button";
import Chat from "./Chat";

export default function ChatEntry() {
  const { isAuthenticated, isLoading, startGuest } = useAuth();
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (isLoading || isAuthenticated) return;
    let active = true;
    setError(null);
    startGuest().catch((failure: { status?: number; message?: string }) => {
      if (!active) return;
      if (failure?.status === 404 && failure.message === "Not Found") {
        setError("The app needs a server restart to load the latest update. In the terminal running the app, press Ctrl+C, run npm run dev, then choose Try again.");
      } else {
        setError(failure?.status === 404
          ? "Direct chat entry isn't available here. You can sign in to continue."
          : "We couldn't open your chat. Please try again in a moment.");
      }
    });
    return () => { active = false; };
  }, [isLoading, isAuthenticated, startGuest, attempt]);

  if (isAuthenticated) return <Chat />;

  return <main className="min-h-screen flex items-center justify-center bg-background px-6">
    <div className="max-w-sm text-center space-y-5">
      {error ? <>
        <h1 className="text-xl font-medium">Let's get you started</h1>
        <p role="alert" className="text-sm text-muted-foreground">{error}</p>
        <div className="flex flex-wrap justify-center gap-3">
          <Button onClick={() => setAttempt(value => value + 1)}>Try again</Button>
          <Button variant="outline" asChild><Link to="/login">Sign in</Link></Button>
          <Button variant="ghost" asChild><Link to="/">Back to home</Link></Button>
        </div>
      </> : <div role="status" className="space-y-4">
        <Loader2 aria-hidden="true" className="h-8 w-8 animate-spin text-primary mx-auto" />
        <p className="text-sm text-muted-foreground">Opening your chat…</p>
      </div>}
    </div>
  </main>;
}
