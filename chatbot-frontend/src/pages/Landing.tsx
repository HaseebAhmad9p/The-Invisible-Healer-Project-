import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  HeartPulse,
  LogOut,
  MessageSquare,
  Package,
  ShieldCheck,
  Sparkles,
  Stethoscope,
} from "lucide-react";
import { Button } from "@/shared/components/ui/button";
import { Badge } from "@/shared/components/ui/badge";
import { Progress } from "@/shared/components/ui/progress";
import heroImage from "@/assets/hero-healing.jpg";
import PublicShell from "@/layouts/PublicShell";
import { useAuth } from "@/features/auth/context/AuthContext";

const features = [
  {
    icon: MessageSquare,
    title: "Guided session flow",
    description: "A calm chat that adapts to your answers without rushing your pace.",
  },
  {
    icon: Stethoscope,
    title: "Symptom context",
    description: "Structured questions that surface what matters most in the moment.",
  },
  {
    icon: ShieldCheck,
    title: "Red-flag awareness",
    description: "Clear highlights for urgent signals so you can act quickly if needed.",
  },
  {
    icon: Activity,
    title: "Progress snapshots",
    description: "Know where you are in the flow and what is coming next.",
  },
  {
    icon: Package,
    title: "Remedies + products",
    description: "Optional comfort suggestions and everyday support options.",
  },
  {
    icon: HeartPulse,
    title: "Whole-person view",
    description: "Mind and body cues, summarized in plain, gentle language.",
  },
];

const steps = [
  {
    title: "Share what you feel",
    description: "Start with a symptom or concern. The session adapts to your input.",
  },
  {
    title: "Answer short prompts",
    description: "Focused questions help clarify patterns and reduce uncertainty.",
  },
  {
    title: "Receive a clear summary",
    description: "Get a non-diagnostic overview and safety guidance in minutes.",
  },
];

const Landing = () => {
  const { isAuthenticated, signOut } = useAuth();

  return (
    <PublicShell
      nav={
        <header className="w-full border-b border-[hsl(var(--border-subtle))] bg-background/85 backdrop-blur">
          <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
            <Link to="/" className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-full border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-700))] flex items-center justify-center shadow-[var(--shadow-base)]">
                <Sparkles className="w-5 h-5 text-[hsl(var(--brand-primary))]" />
              </div>
              <div className="leading-tight">
                <p className="text-sm font-semibold text-[hsl(var(--text-primary))]">Invisible Healer</p>
                <p className="text-xs text-[hsl(var(--text-tertiary))]">Gentle guidance</p>
              </div>
            </Link>
            <div className="flex items-center gap-4">
              <div className="hidden md:flex items-center gap-6 text-sm text-[hsl(var(--text-secondary))]">
                <a href="#features" className="hover:text-[hsl(var(--text-primary))] transition-colors">
                  Features
                </a>
                <a href="#how" className="hover:text-[hsl(var(--text-primary))] transition-colors">
                  How it works
                </a>
              </div>
              <div className="flex items-center gap-2">
                {isAuthenticated ? (
                  <>
                    <Button variant="ghost" size="sm" asChild>
                      <Link to="/chat">Continue</Link>
                    </Button>
                    <Button variant="outline" size="sm" onClick={() => void signOut()}>
                      <LogOut className="w-4 h-4 mr-2" />
                      Sign out
                    </Button>
                  </>
                ) : (
                  <>
                    <Button variant="ghost" size="sm" asChild>
                      <Link to="/login">Login</Link>
                    </Button>
                    <Button variant="outline" size="sm" asChild>
                      <Link to="/signup">Register</Link>
                    </Button>
                  </>
                )}
              </div>
            </div>
          </div>
        </header>
      }
      footer={
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-2 text-sm font-semibold text-[hsl(var(--text-primary))]">
            <Sparkles className="w-4 h-4 text-[hsl(var(--brand-primary))]" />
            Invisible Healer
          </div>
          <p className="text-xs text-[hsl(var(--text-tertiary))]">
            Educational guidance only. Not a diagnosis or medical advice.
          </p>
          <p className="text-xs text-[hsl(var(--text-tertiary))]">(c) 2025 Invisible Healer</p>
        </div>
      }
    >
      <main>
        <section className="relative overflow-hidden">
          <div className="absolute inset-0">
            <img src={heroImage} alt="Calm healing aura" className="w-full h-full object-cover opacity-25" />
            <div className="absolute inset-0 bg-gradient-to-b from-background/90 via-background/95 to-background" />
            <div className="absolute -top-32 right-0 w-[420px] h-[420px] rounded-full bg-[hsl(var(--accent-100)/0.18)] blur-[120px]" />
            <div className="absolute -bottom-24 left-[-60px] w-[320px] h-[320px] rounded-full bg-[hsl(var(--surface-500)/0.55)] blur-[120px]" />
          </div>

          <div className="relative max-w-6xl mx-auto px-6 pt-16 pb-20">
            <div className="grid lg:grid-cols-[1.1fr_0.9fr] gap-12 items-center">
              <div className="space-y-6">
                <div className="inline-flex items-center gap-2 rounded-full border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-700)/0.7)] px-3 py-1.5 text-xs text-[hsl(var(--text-secondary))]">
                  <Sparkles className="w-4 h-4 text-[hsl(var(--brand-primary))]" />
                  Calm, structured wellness sessions
                </div>
                <h1 className="text-[42px] sm:text-[52px] font-semibold leading-[1.05] text-[hsl(var(--text-primary))]">
                  Clear guidance for what you are feeling
                </h1>
                <p className="text-sm sm:text-base text-[hsl(var(--text-secondary))] max-w-xl">
                  Describe your symptoms, answer a few thoughtful prompts, and receive a gentle summary that keeps
                  safety in view without overwhelming you.
                </p>
                <div className="flex flex-col sm:flex-row gap-3">
                  <Button size="lg" asChild>
                    <Link to="/chat">
                      Start Session
                      <ArrowRight className="w-4 h-4" />
                    </Link>
                  </Button>
                  <Button variant="outline" size="lg" asChild>
                    <a href="#how">How it works</a>
                  </Button>
                </div>
                <div className="flex items-center gap-2 text-xs text-[hsl(var(--text-tertiary))]">
                  <ShieldCheck className="w-4 h-4 text-[hsl(var(--brand-primary))]" />
                  Non-diagnostic, educational guidance only.
                </div>
              </div>

              <div className="relative">
                <div className="absolute -top-6 right-4 w-28 h-28 rounded-full bg-[hsl(var(--accent-100)/0.2)] blur-[50px] glow-pulse-soft" />
                <div className="rounded-3xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700)/0.85)] backdrop-blur p-6 shadow-[var(--shadow-large)] space-y-4">
                  <div className="flex items-center justify-between text-xs text-[hsl(var(--text-tertiary))]">
                    <span>Session snapshot</span>
                    <span className="inline-flex items-center gap-2">
                      <span className="h-2 w-2 rounded-full bg-[hsl(var(--status-success))]" />
                      Live
                    </span>
                  </div>
                  <div className="rounded-2xl border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] p-4 space-y-3">
                    <p className="text-xs uppercase tracking-wide text-[hsl(var(--text-tertiary))]">Detected symptoms</p>
                    <div className="flex flex-wrap gap-2">
                      {["Headache", "Chest tightness", "Fatigue"].map((item) => (
                        <Badge
                          key={item}
                          variant="secondary"
                          className="border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-600))] text-[hsl(var(--text-primary))]"
                        >
                          {item}
                        </Badge>
                      ))}
                    </div>
                  </div>
                  <div className="rounded-2xl border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] p-4 space-y-2">
                    <div className="flex items-center justify-between text-xs text-[hsl(var(--text-tertiary))]">
                      <span>Progress</span>
                      <span>45%</span>
                    </div>
                    <Progress value={45} className="h-2 bg-[hsl(var(--surface-600))]" />
                    <p className="text-xs text-[hsl(var(--text-tertiary))]">Question 4 of 9</p>
                  </div>
                  <div className="rounded-2xl border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] p-4">
                    <p className="text-xs uppercase tracking-wide text-[hsl(var(--text-tertiary))] mb-2">Possible patterns</p>
                    <ul className="space-y-2 text-xs text-[hsl(var(--text-secondary))]">
                      {["Stress response", "Sleep disruption", "Muscle tension"].map((item) => (
                        <li key={item} className="flex items-center gap-2">
                          <span className="h-1.5 w-1.5 rounded-full bg-[hsl(var(--brand-primary))]" />
                          {item}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section id="features" className="py-20">
          <div className="max-w-6xl mx-auto px-6">
            <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between mb-10">
              <div className="space-y-2">
                <p className="text-xs uppercase tracking-[0.28em] text-[hsl(var(--text-tertiary))]">Guided care</p>
                <h2 className="text-[32px] sm:text-[36px] font-semibold text-[hsl(var(--text-primary))]">
                  Modern, calm support built for clarity
                </h2>
              </div>
              <p className="text-sm text-[hsl(var(--text-secondary))] max-w-lg">
                Built to feel quiet and reassuring, with a focus on the right questions and grounded information.
              </p>
            </div>

            <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
              {features.map((feature) => {
                const Icon = feature.icon;
                return (
                  <div
                    key={feature.title}
                    className="rounded-2xl border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-700))] p-5 shadow-[var(--shadow-base)] transition-all hover:-translate-y-1 hover:shadow-[var(--shadow-elevated)]"
                  >
                    <div className="w-11 h-11 rounded-2xl bg-[hsl(var(--surface-600))] border border-[hsl(var(--border-subtle))] flex items-center justify-center text-[hsl(var(--brand-primary))] mb-4">
                      <Icon className="w-5 h-5" />
                    </div>
                    <h3 className="text-[18px] font-semibold text-[hsl(var(--text-primary))] mb-2">
                      {feature.title}
                    </h3>
                    <p className="text-sm text-[hsl(var(--text-secondary))] leading-relaxed">
                      {feature.description}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        <section id="how" className="py-20 bg-gradient-to-b from-[hsl(var(--surface-800))] to-[hsl(var(--background))]">
          <div className="max-w-6xl mx-auto px-6">
            <div className="grid lg:grid-cols-[0.9fr_1.1fr] gap-10 items-start">
              <div className="space-y-6">
                <h2 className="text-[32px] sm:text-[36px] font-semibold text-[hsl(var(--text-primary))]">
                  How it works
                </h2>
                <p className="text-sm text-[hsl(var(--text-secondary))]">
                  The flow stays focused and calm, so you can move from uncertainty to a clear summary without noise.
                </p>
                <Button size="lg" asChild>
                  <Link to="/chat">Begin Assessment</Link>
                </Button>
              </div>
              <div className="space-y-4">
                {steps.map((step, index) => (
                  <div
                    key={step.title}
                    className="rounded-2xl border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-700))] p-5 shadow-[var(--shadow-base)]"
                  >
                    <div className="flex items-start gap-4">
                      <div className="w-10 h-10 rounded-full border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-600))] flex items-center justify-center text-sm font-semibold text-[hsl(var(--text-primary))]">
                        {String(index + 1).padStart(2, "0")}
                      </div>
                      <div>
                        <h3 className="text-[18px] font-semibold text-[hsl(var(--text-primary))] mb-1">
                          {step.title}
                        </h3>
                        <p className="text-sm text-[hsl(var(--text-secondary))]">{step.description}</p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>

        <section className="py-16">
          <div className="max-w-6xl mx-auto px-6">
            <div className="rounded-3xl border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-700))] p-6 sm:p-8 shadow-[var(--shadow-base)] flex flex-col md:flex-row gap-6">
              <div className="w-12 h-12 rounded-2xl bg-[hsl(var(--brand-primary)/0.12)] border border-[hsl(var(--border-subtle))] flex items-center justify-center text-[hsl(var(--brand-primary))]">
                <ShieldCheck className="w-6 h-6" />
              </div>
              <div className="space-y-3">
                <h3 className="text-[20px] font-semibold text-[hsl(var(--text-primary))]">
                  Safety and trust come first
                </h3>
                <p className="text-sm text-[hsl(var(--text-secondary))] max-w-2xl">
                  The Invisible Healer is an educational guide. It does not provide medical advice, diagnosis, or
                  treatment. If you have urgent concerns, contact a healthcare professional.
                </p>
                <div className="flex flex-wrap gap-3 text-xs text-[hsl(var(--text-tertiary))]">
                  <span className="inline-flex items-center gap-2">
                    <span className="h-1.5 w-1.5 rounded-full bg-[hsl(var(--brand-primary))]" />
                    Educational only
                  </span>
                  <span className="inline-flex items-center gap-2">
                    <span className="h-1.5 w-1.5 rounded-full bg-[hsl(var(--brand-primary))]" />
                    No diagnosis
                  </span>
                  <span className="inline-flex items-center gap-2">
                    <span className="h-1.5 w-1.5 rounded-full bg-[hsl(var(--brand-primary))]" />
                    Clear next steps
                  </span>
                </div>
              </div>
            </div>
          </div>
        </section>
      </main>
    </PublicShell>
  );
};

export default Landing;
