import heroImage from "@/assets/hero-healing.jpg";
import PublicShell from "@/layouts/PublicShell";
import ForgotPasswordForm from "@/features/auth/components/ForgotPasswordForm";

const ForgotPassword = () => {
  return (
    <PublicShell>
      <main className="grid lg:grid-cols-2 min-h-screen">
        <div className="flex items-center justify-center px-6 py-12">
          <ForgotPasswordForm />
        </div>

        <div className="hidden lg:block relative">
          <div
            className="absolute inset-0 auth-visual"
            style={{ backgroundImage: `url(${heroImage})` }}
            aria-hidden
          />
          <div className="absolute inset-0 bg-background/60" />
        </div>
      </main>
    </PublicShell>
  );
};

export default ForgotPassword;
