import Navigation from "@/shared/components/Navigation";
import PublicShell from "@/layouts/PublicShell";
const Dashboard = () => {
  return (
    <PublicShell nav={<Navigation />}>
      <main className="container mx-auto px-6 py-12">
        <div className="max-w-5xl mx-auto">
          <h2 className="text-[36px] font-semibold leading-[1.15] text-[hsl(var(--text-primary))] animate-fade-in">
            Dashboard
          </h2>
        </div>
      </main>
    </PublicShell>
  );
};

export default Dashboard;
