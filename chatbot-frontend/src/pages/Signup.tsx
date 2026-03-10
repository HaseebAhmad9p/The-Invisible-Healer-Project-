import heroImage from "@/assets/hero-healing.jpg";
import SignupForm from "@/features/auth/components/SignupForm";
import PublicShell from "@/layouts/PublicShell";

const Signup = () => {
  return (
    <PublicShell>
      <main className="grid lg:grid-cols-2 min-h-screen">
        {/* Left: Form */}
        <div className="flex items-center justify-center px-6 py-12">
          <SignupForm />
        </div>

        {/* Right: Visual */}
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

export default Signup;
