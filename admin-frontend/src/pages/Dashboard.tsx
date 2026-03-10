import { useEffect, useState } from "react";
import { AdminLayout } from "@/layouts/AdminLayout";
import { StatCard } from "@/shared/components/StatCard";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import {
  Heart,
  Stethoscope,
  Package,
  Pill,
  Apple,
  AlertTriangle,
  Activity,
  Loader2,
} from "lucide-react";
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";
import { supabase } from "@/lib/supabase";

interface DashboardStats {
  healthIssues: number;
  symptoms: number;
  products: number;
  remedies: number;
  foods: number;
  redFlags: number;
  categories: number;
  foodCategories: number;
}

interface RecentChange {
  id: string;
  action: "Created" | "Updated";
  entity: string;
  name: string;
  updatedAt: string;
}

const RECENT_TABLES = [
  { table: "health_issues", label: "Health Issue" },
  { table: "symptoms", label: "Symptom" },
  { table: "products", label: "Product" },
  { table: "remedies", label: "Remedy" },
  { table: "foods", label: "Food" },
  { table: "red_flags", label: "Red Flag" },
  { table: "categories", label: "Category" },
  { table: "food_categories", label: "Food Category" },
] as const;

// Helper: get exact count from a table quickly
async function getTableCount(tableName: string): Promise<number> {
  const { count, error } = await supabase.from(tableName).select("*", { count: "exact", head: true });

  if (error) {
    console.error(`Failed to count "${tableName}":`, error.message);
    return 0;
  }

  return count ?? 0;
}

function formatRelativeTime(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Unknown";

  const diffMs = Date.now() - date.getTime();
  const diffMinutes = Math.floor(diffMs / 60000);

  if (diffMinutes < 1) return "Just now";
  if (diffMinutes < 60) return `${diffMinutes} min ago`;

  const diffHours = Math.floor(diffMinutes / 60);
  if (diffHours < 24) return `${diffHours} hour${diffHours === 1 ? "" : "s"} ago`;

  const diffDays = Math.floor(diffHours / 24);
  if (diffDays < 7) return `${diffDays} day${diffDays === 1 ? "" : "s"} ago`;

  return date.toLocaleDateString();
}

function buildMonthlyChartData(items: RecentChange[]) {
  const now = new Date();
  const buckets = Array.from({ length: 6 }, (_, index) => {
    const date = new Date(now.getFullYear(), now.getMonth() - (5 - index), 1);
    const key = `${date.getFullYear()}-${date.getMonth()}`;
    const label = date.toLocaleString("en-US", { month: "short" });
    return { key, name: label, entries: 0 };
  });

  const bucketMap = new Map(buckets.map((bucket) => [bucket.key, bucket]));
  items.forEach((item) => {
    const date = new Date(item.updatedAt);
    if (Number.isNaN(date.getTime())) return;
    const key = `${date.getFullYear()}-${date.getMonth()}`;
    const bucket = bucketMap.get(key);
    if (bucket) {
      bucket.entries += 1;
    }
  });

  return buckets.map(({ name, entries }) => ({ name, entries }));
}

export default function Dashboard() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [recentChanges, setRecentChanges] = useState<RecentChange[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        /**
         * ✅ Put your REAL Supabase table names here.
         * If your tables are named differently, change these strings.
         */
        const TABLES = {
          healthIssues: "health_issues",
          symptoms: "symptoms",
          products: "products",
          remedies: "remedies",
          foods: "foods",
          redFlags: "red_flags",
          categories: "categories",
          foodCategories: "food_categories",
        } as const;

        const [
          healthIssues,
          symptoms,
          products,
          remedies,
          foods,
          redFlags,
          categories,
          foodCategories,
        ] = await Promise.all([
          getTableCount(TABLES.healthIssues),
          getTableCount(TABLES.symptoms),
          getTableCount(TABLES.products),
          getTableCount(TABLES.remedies),
          getTableCount(TABLES.foods),
          getTableCount(TABLES.redFlags),
          getTableCount(TABLES.categories),
          getTableCount(TABLES.foodCategories),
        ]);

        setStats({
          healthIssues,
          symptoms,
          products,
          remedies,
          foods,
          redFlags,
          categories,
          foodCategories,
        });
      } catch (error) {
        console.error("Failed to fetch dashboard stats:", error);
        setStats({
          healthIssues: 0,
          symptoms: 0,
          products: 0,
          remedies: 0,
          foods: 0,
          redFlags: 0,
          categories: 0,
          foodCategories: 0,
        });
      }
    };

    const fetchRecentChanges = async () => {
      try {
        const recentData = await Promise.all(
          RECENT_TABLES.map(async ({ table, label }) => {
            const { data, error } = await supabase
              .from(table)
              .select("id,name,updated_at,created_at")
              .order("updated_at", { ascending: false })
              .limit(4);

            if (error) {
              console.error(`Failed to fetch recent changes for ${table}:`, error.message);
              return [];
            }

            return (data ?? []).map((row) => {
              const updatedAt = row.updated_at ?? row.created_at ?? new Date().toISOString();
              const createdAt = row.created_at ?? updatedAt;
              const action =
                new Date(updatedAt).getTime() - new Date(createdAt).getTime() < 5 * 60 * 1000
                  ? "Created"
                  : "Updated";

              return {
                id: row.id ?? `${table}-${updatedAt}`,
                action,
                entity: label,
                name: row.name ?? row.id ?? "Untitled",
                updatedAt,
              } as RecentChange;
            });
          }),
        );

        const merged = recentData.flat();
        merged.sort((a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime());
        setRecentChanges(merged.slice(0, 8));
      } catch (error) {
        console.error("Failed to fetch recent changes:", error);
        setRecentChanges([]);
      }
    };

    const loadDashboard = async () => {
      await Promise.all([fetchStats(), fetchRecentChanges()]);
      setLoading(false);
    };

    loadDashboard();
  }, []);

  if (loading) {
    return (
      <AdminLayout>
        <div className="flex items-center justify-center min-h-[60vh]">
          <Loader2 className="w-8 h-8 animate-spin text-muted-foreground" />
        </div>
      </AdminLayout>
    );
  }

  const statCards = [
    { title: "Health Issues", value: stats?.healthIssues ?? 0, icon: <Heart className="w-5 h-5 gold-icon" /> },
    { title: "Symptoms", value: stats?.symptoms ?? 0, icon: <Stethoscope className="w-5 h-5 gold-icon" /> },
    { title: "Products", value: stats?.products ?? 0, icon: <Package className="w-5 h-5 gold-icon" /> },
    { title: "Remedies", value: stats?.remedies ?? 0, icon: <Pill className="w-5 h-5 gold-icon" /> },
    { title: "Foods", value: stats?.foods ?? 0, icon: <Apple className="w-5 h-5 gold-icon" /> },
    { title: "Red Flags", value: stats?.redFlags ?? 0, icon: <AlertTriangle className="w-5 h-5 gold-icon" /> },
  ];

  const chartData = buildMonthlyChartData(recentChanges);

  return (
    <AdminLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold">Dashboard</h1>
          <p className="text-muted-foreground">Overview of your content management system</p>
        </div>

        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
          {statCards.map((stat) => (
            <StatCard key={stat.title} {...stat} />
          ))}
        </div>

        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Activity className="w-5 h-5 gold-icon" />
                New Entries Over Time
              </CardTitle>
              <CardDescription>Content creation trends</CardDescription>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={250}>
                <AreaChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                  <XAxis dataKey="name" stroke="hsl(var(--muted-foreground))" fontSize={12} />
                  <YAxis stroke="hsl(var(--muted-foreground))" fontSize={12} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "hsl(var(--card))",
                      border: "1px solid hsl(var(--border))",
                      borderRadius: "8px",
                      color: "hsl(var(--foreground))",
                    }}
                    labelStyle={{ color: "hsl(var(--foreground))" }}
                  />
                  <Area
                    type="monotone"
                    dataKey="entries"
                    stroke="hsl(var(--primary))"
                    fill="hsl(var(--primary) / 0.2)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Recent Activity</CardTitle>
              <CardDescription>Latest content changes</CardDescription>
            </CardHeader>
            <CardContent>
              {recentChanges.length === 0 ? (
                <p className="text-sm text-muted-foreground">No recent changes yet.</p>
              ) : (
                <div className="space-y-4">
                  {recentChanges.map((item) => (
                    <div
                      key={`${item.entity}-${item.id}-${item.updatedAt}`}
                      className="flex items-center justify-between py-2 border-b border-border last:border-0"
                    >
                      <div>
                        <p className="text-sm font-medium">
                          {item.action} <span className="text-muted-foreground">{item.entity}</span>
                        </p>
                        <p className="text-sm text-muted-foreground">{item.name}</p>
                      </div>
                      <span className="text-xs text-muted-foreground">{formatRelativeTime(item.updatedAt)}</span>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </AdminLayout>
  );
}
