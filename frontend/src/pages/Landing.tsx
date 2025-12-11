import { Link } from "react-router-dom";
import { Sparkles, Brain, Heart, Zap } from "lucide-react";
import { Button } from "@/shared/components/ui/button";
import heroImage from "@/assets/hero-healing.jpg";

const features = [
  { icon: Brain, title: "AI Insights", description: "Gentle, tailored guidance rooted in your patterns." },
  { icon: Heart, title: "Holistic View", description: "Mind, body, and energy aligned in one calm space." },
  { icon: Zap, title: "Energy Visuals", description: "Minimal visuals to keep focus on what matters." },
];

const Landing = () => {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <section className="relative overflow-hidden py-[96px]">
        <div className="absolute inset-0 z-0">
          <img src={heroImage} alt="Calm healing aura" className="w-full h-full object-cover opacity-35" />
          <div className="absolute inset-0 bg-gradient-to-b from-background/80 via-background/85 to-background" />
        </div>

        <div className="relative z-10 max-w-7xl mx-auto px-12 space-y-8">
          <div className="flex justify-end gap-3">
            <Link to="/signup">
              <Button className="shadow-[0_0_20px_var(--accent-glow)]">Register</Button>
            </Link>
            <Link to="/login">
              <Button variant="outline">Login</Button>
            </Link>
          </div>
          <div className="inline-flex items-center gap-2 px-3 py-2 rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700)/0.85)]">
            <Sparkles className="w-4 h-4 text-[hsl(var(--accent-100))]" />
            <span className="text-caption text-[hsl(var(--text-secondary))]">Healing AI</span>
          </div>

          <div className="grid lg:grid-cols-2 gap-18 items-start">
            <div className="space-y-4">
              <h1 className="text-[48px] font-semibold leading-[1.1] text-[hsl(var(--text-primary))]">Invisible Healer</h1>
              <h2 className="text-[36px] font-semibold leading-[1.15] text-[hsl(var(--accent-100))]">
                Calm guidance for your wellness journey
              </h2>
              <p className="text-sm text-[hsl(var(--text-secondary))] max-w-xl">
                Premium, minimal, and deeply calming AI support to align your mind, body, and energy—without distraction.
              </p>
              <div className="flex flex-col sm:flex-row gap-3 pt-1">
                <Link to="/chat">
                  <Button variant="outline">Try AI Chat</Button>
                </Link>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="py-[96px] bg-gradient-to-b from-background to-[hsl(var(--surface-800))]">
        <div className="max-w-7xl mx-auto px-10 space-y-10">
          <div className="space-y-2">
            <h3 className="text-[36px] font-semibold text-[hsl(var(--text-primary))]">Healing, Simplified</h3>
            <p className="text-sm text-[hsl(var(--text-secondary))] max-w-2xl">
              Grounded technology meets calm, consistent design. Every element feels intentional and easy.
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-6">
            {features.map((feature) => (
              <div key={feature.title} className="card-premium space-y-3">
                <div className="w-12 h-12 rounded-[16px] bg-[hsl(var(--surface-600))] flex items-center justify-center text-[hsl(var(--accent-100))]">
                  <feature.icon className="w-5 h-5" />
                </div>
                <h4 className="text-[20px] font-semibold text-[hsl(var(--text-primary))]">{feature.title}</h4>
                <p className="text-sm text-[hsl(var(--text-secondary))] leading-[1.6]">{feature.description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
};

export default Landing;
