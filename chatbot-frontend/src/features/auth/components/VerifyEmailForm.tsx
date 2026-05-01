import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { authApi } from "@/features/auth/api/authApi";
import { useAuth } from "@/features/auth/context/AuthContext";

const VerifyEmailForm = () => {
  const [searchParams] = useSearchParams();
  const token = useMemo(() => (searchParams.get("token") || "").trim(), [searchParams]);
  const { refreshUser } = useAuth();
  const [status, setStatus] = useState<"idle" | "loading" | "success" | "error">("idle");
  const [message, setMessage] = useState<string>("");

  useEffect(() => {
    if (!token) {
      setStatus("error");
      setMessage("Missing verification token.");
      return;
    }
    let active = true;
    setStatus("loading");
    authApi
      .verifyEmailToken({ token })
      .then(async (response) => {
        if (!active) return;
        await refreshUser().catch(() => undefined);
        setStatus("success");
        setMessage(response.message || "Email verified successfully.");
      })
      .catch((error) => {
        if (!active) return;
        const errMessage = error instanceof Error ? error.message : "Verification failed.";
        setStatus("error");
        setMessage(errMessage);
      });

    return () => {
      active = false;
    };
  }, [refreshUser, token]);

  return (
    <div className="w-full max-w-md space-y-8 animate-fade-in card-premium">
      <div className="space-y-2">
        <p className="text-caption text-[hsl(var(--text-secondary))]">Account security</p>
        <h1 className="text-[36px] font-semibold leading-[1.15]">Verify your email</h1>
      </div>

      <div className="space-y-2">
        {status === "loading" && <p className="text-sm text-[hsl(var(--text-secondary))]">Verifying token...</p>}
        {status === "success" && <p className="text-sm text-emerald-400">{message}</p>}
        {status === "error" && <p className="text-sm text-red-400">{message}</p>}
      </div>

      <p className="text-sm text-[hsl(var(--text-secondary))] text-center">
        Continue to{" "}
        <Link to="/login" className="text-[hsl(var(--accent-100))] font-semibold hover:text-[hsl(var(--accent-200))]">
          login
        </Link>{" "}
        or{" "}
        <Link to="/chat" className="text-[hsl(var(--accent-100))] font-semibold hover:text-[hsl(var(--accent-200))]">
          chat
        </Link>
        .
      </p>
    </div>
  );
};

export default VerifyEmailForm;
