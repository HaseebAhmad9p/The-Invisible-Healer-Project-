import { Bell, Droplets, Palette, Shield, User } from "lucide-react";
import { Button } from "@/shared/components/ui/button";
import { Input } from "@/shared/components/ui/input";
import { Switch } from "@/shared/components/ui/switch";
import { useSettings } from "../hooks/useSettings";

const SettingsForm = () => {
  const { palettes, isDark, toggleTheme, colorTheme, setColorTheme, mounted, savePreferences } = useSettings();

  return (
    <main className="container mx-auto px-6 py-12">
      <div className="max-w-4xl mx-auto">
        <div className="mb-8 animate-fade-in">
          <h2 className="text-[36px] font-semibold leading-[1.15] mb-2 text-[hsl(var(--text-primary))]">Your Settings</h2>
          <p className="text-sm text-[hsl(var(--text-secondary))]">Tune the experience to match your flow</p>
        </div>

        <div className="card-premium p-6 mb-8 animate-fade-in">
          <div className="flex items-center gap-4 mb-6">
            <div className="w-24 h-24 rounded-full bg-gradient-to-br from-accent/20 to-secondary/20 flex items-center justify-center">
              <User className="w-12 h-12 text-accent" />
            </div>
            <div className="flex-1">
              <h3 className="text-[20px] font-semibold text-[hsl(var(--text-primary))] mb-1">Wellness Seeker</h3>
              <p className="text-sm text-[hsl(var(--text-secondary))]">Member since January 2025</p>
            </div>
            <Button variant="outline">Edit Info</Button>
          </div>
        </div>

        <div className="space-y-6">
          <div className="card-premium p-6 animate-fade-in" style={{ animationDelay: "0.1s" }}>
            <h3 className="flex items-center gap-2 text-[20px] font-semibold text-[hsl(var(--text-primary))] mb-4">
              <User className="w-5 h-5 text-accent" />
              <span>Account Settings</span>
            </h3>
            <div className="space-y-4">
              <div>
                <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Full Name</label>
                <Input placeholder="Enter your name" />
              </div>
              <div>
                <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Email</label>
                <Input type="email" placeholder="your@email.com" />
              </div>
            </div>
          </div>

          <div className="card-premium p-6 space-y-6 animate-fade-in" style={{ animationDelay: "0.2s" }}>
            <h3 className="flex items-center gap-2 text-[20px] font-semibold text-[hsl(var(--text-primary))]">
              <Palette className="w-5 h-5 text-accent" />
              <span>Appearance</span>
            </h3>

            <div className="flex items-center justify-between p-4 rounded-[16px] bg-muted/20">
              <div>
                <p className="font-medium text-[hsl(var(--text-primary))]">Dark Mode</p>
                <p className="text-sm text-[hsl(var(--text-secondary))]">Switch between light and dark themes.</p>
              </div>
              <Switch checked={isDark} onCheckedChange={toggleTheme} disabled={!mounted} />
            </div>

            <div className="space-y-3">
              <div className="flex items-center gap-2">
                <Droplets className="w-4 h-4 text-accent" />
                <div>
                  <p className="font-medium text-[hsl(var(--text-primary))]">Color Theme</p>
                  <p className="text-sm text-[hsl(var(--text-secondary))]">Choose your primary accent palette.</p>
                </div>
              </div>
              <div className="grid md:grid-cols-2 gap-3">
                {palettes.map((palette) => (
                  <button
                    key={palette.id}
                    onClick={() => setColorTheme(palette.id)}
                    className={`w-full text-left p-4 rounded-[12px] border transition-all duration-200 ${
                      colorTheme === palette.id
                        ? "border-accent/60 bg-accent/5"
                        : "border-border bg-muted/20 hover:bg-muted/30"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-4">
                      <div className="space-y-1">
                        <p className="font-heading font-semibold text-[hsl(var(--text-primary))]">{palette.title}</p>
                        <p className="text-sm text-[hsl(var(--text-secondary))] leading-relaxed">{palette.description}</p>
                      </div>
                      <span aria-hidden className={`w-14 h-14 rounded-[12px] bg-gradient-to-br ${palette.previewClass}`} />
                    </div>
                  </button>
                ))}
              </div>
            </div>
          </div>

          <div className="card-premium p-6 animate-fade-in" style={{ animationDelay: "0.3s" }}>
            <h3 className="flex items-center gap-2 text-[20px] font-semibold text-[hsl(var(--text-primary))] mb-6">
              <Bell className="w-5 h-5 text-accent" />
              <span>Notifications</span>
            </h3>
            <div className="space-y-4">
              {[
                { label: "Daily Wellness Reminders", description: "Get reminded about your routines" },
                { label: "AI Healing Insights", description: "Receive personalized wellness tips" },
                { label: "Progress Updates", description: "Track your healing journey milestones" },
              ].map((item, index) => (
                <div key={index} className="flex items-center justify-between p-4 rounded-[16px] bg-muted/20">
                  <div>
                    <p className="font-medium text-[hsl(var(--text-primary))]">{item.label}</p>
                    <p className="text-sm text-[hsl(var(--text-secondary))]">{item.description}</p>
                  </div>
                  <Switch />
                </div>
              ))}
            </div>
          </div>

          <div className="card-premium p-6 animate-fade-in" style={{ animationDelay: "0.4s" }}>
            <h3 className="flex items-center gap-2 text-[20px] font-semibold text-[hsl(var(--text-primary))] mb-6">
              <Shield className="w-5 h-5 text-accent" />
              <span>Privacy & Security</span>
            </h3>
            <div className="space-y-4">
              <Button variant="outline" className="w-full justify-start">
                Change Password
              </Button>
              <Button variant="outline" className="w-full justify-start">
                Download My Data
              </Button>
              <Button variant="outline" className="w-full justify-start text-destructive border-destructive/30 hover:bg-destructive/10">
                Delete Account
              </Button>
            </div>
          </div>
        </div>

        <div className="mt-8 flex justify-end animate-fade-in" style={{ animationDelay: "0.5s" }}>
          <Button className="px-8" onClick={savePreferences}>
            Save Changes
          </Button>
        </div>
      </div>
    </main>
  );
};

export default SettingsForm;
