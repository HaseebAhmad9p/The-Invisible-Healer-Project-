import { Link, useLocation } from "react-router-dom";
import { Sparkles, MessageSquare } from "lucide-react";
import { cn } from "@/lib/utils";

const Navigation = () => {
  const location = useLocation();

  // Settings link removed for MVP (no backend support yet)
  const navItems = [
    { to: "/chat", icon: MessageSquare, label: "AI Chat" },
  ];

  const isActive = (path: string) => location.pathname === path;

  return (
    <nav className="w-full h-16 bg-[hsl(var(--bg-app))] border-b border-[hsl(var(--border-subtle))] flex items-center justify-between px-8">
      <Link to="/" className="flex items-center group">
        <div className="relative rounded-full bg-transparent">
          <Sparkles className="w-8 h-8 text-[hsl(var(--brand-primary))] drop-shadow-[0_0_12px_hsl(var(--brand-primary)/0.35)]" />
          <div className="absolute inset-0 rounded-full blur-lg bg-[hsl(var(--brand-primary))]/20 group-hover:bg-[hsl(var(--brand-primary))]/30 transition-all" />
        </div>
      </Link>

      <div className="flex items-center gap-3">
        {navItems.map((item) => {
          const active = isActive(item.to);
          return (
            <Link
              key={item.to}
              to={item.to}
              className={cn(
                "flex items-center gap-2 text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))] transition-all duration-200 px-3 py-2 rounded-[12px]",
                active &&
                  "bg-[hsl(var(--brand-primary))] text-[hsl(var(--text-inverse))] shadow-[var(--shadow-brand)] hover:bg-[hsl(var(--brand-primary-hover))]"
              )}
            >
              <item.icon
                className={cn(
                  "w-4 h-4",
                  active ? "text-[hsl(var(--text-inverse))]" : "text-[hsl(var(--text-secondary))]"
                )}
              />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </div>
    </nav>
  );
};

export default Navigation;
