import { useState, useEffect } from "react";
import { Link, useLocation } from "react-router-dom";
import { Sparkles, LayoutDashboard, MessageSquare, Stethoscope, User } from "lucide-react";
import { cn } from "@/lib/utils";

const Navigation = () => {
  const [isScrolled, setIsScrolled] = useState(false);
  const location = useLocation();

  useEffect(() => {
    const handleScroll = () => {
      setIsScrolled(window.scrollY > 20);
    };
    window.addEventListener("scroll", handleScroll);
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  const navItems = [
    { to: "/dashboard", icon: LayoutDashboard, label: "Dashboard" },
    { to: "/chat", icon: MessageSquare, label: "AI Chat" },
    { to: "/symptom-checker", icon: Stethoscope, label: "Symptoms" },
    { to: "/settings", icon: User, label: "Settings" },
  ];

  const isActive = (path: string) => location.pathname === path;

  return (
    <nav className="w-full h-16 bg-[#0C1220] flex items-center justify-between px-8">
      <Link to="/" className="flex items-center group">
        <div className="relative rounded-full bg-transparent">
          <Sparkles className="w-8 h-8 text-white drop-shadow-md" />
          <div className="absolute inset-0 rounded-full blur-lg bg-white/20 group-hover:bg-white/28 transition-all" />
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
                "flex items-center gap-2 text-white/70 hover:text-white/90 transition-all duration-200 px-3 py-2 rounded-[12px]",
                active &&
                  "bg-[#1E4FFB]/90 text-white shadow-[0_0_12px_rgba(30,79,251,0.3)] hover:bg-[#2D62FF]/95"
              )}
            >
              <item.icon
                className={cn(
                  "w-4 h-4",
                  active ? "stroke-white" : "stroke-white/75"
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
