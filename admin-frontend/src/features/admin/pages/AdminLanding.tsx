import { Link } from "react-router-dom";
import { Button } from "@/shared/components/ui/button";
import { toast } from "@/shared/components/ui/sonner";
import AdminShell from "@/layouts/AdminShell";

const adminSections = [
  { label: "Health Issues", path: "/health-issues" },
  { label: "Symptoms", path: "/symptoms" },
  { label: "Remedies", path: "/remedies" },
  { label: "Products", path: "/products" },
  { label: "Foods", path: "/foods" },
  { label: "Categories", path: "/categories" },
  { label: "Food Categories", path: "/food-categories" },
  { label: "Red Flags", path: "/red-flags" },
];

const AdminLanding = () => {
  const handleComingSoon = () => {
    toast("Coming soon", {
      className: "bg-[hsl(var(--surface-2))] text-[hsl(var(--text-primary))] border-[hsl(var(--border-default))]",
    });
  };

  return (
    <AdminShell
      title="Admin"
      description="Manage core knowledge sections for The Invisible Healer."
      actions={
        <Button variant="outline" asChild>
          <a href="https://theinvisiblehealer.com" target="_blank" rel="noopener noreferrer">
            Go to Chatbot
          </a>
        </Button>
      }
    >

      <div className="card-premium p-6">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {adminSections.map((section) =>
            section.path ? (
              <Button key={section.label} variant="outline" className="w-full justify-start" asChild>
                <Link to={section.path}>{section.label}</Link>
              </Button>
            ) : (
              <Button
                key={section.label}
                type="button"
                variant="outline"
                className="w-full justify-start"
                onClick={handleComingSoon}
              >
                {section.label}
              </Button>
            ),
          )}
        </div>
      </div>
    </AdminShell>
  );
};

export default AdminLanding;
