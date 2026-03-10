import { useCallback } from "react";
import { Link } from "react-router-dom";
import CatalogList from "@/features/catalog/components/CatalogList";
import { useCatalogList } from "@/features/catalog/hooks/useCatalogList";
import { healthIssueApi, type HealthIssueSuggestion } from "@/features/chat/api/healthIssueApi";
import CatalogShell from "@/layouts/CatalogShell";
import { Badge } from "@/shared/components/ui/badge";
import { Input } from "@/shared/components/ui/input";

const HealthIssues = () => {
  const fetchHealthIssues = useCallback((query?: string) => healthIssueApi.list(query, 200), []);
  const { items, status, error, query, setQuery, reload } =
    useCatalogList<HealthIssueSuggestion>(fetchHealthIssues);

  const resultsLabel =
    status === "loading" ? "Loading..." : status === "loaded" ? `${items.length} results` : "";

  return (
    <CatalogShell title="Health Issues" subtitle="Browse conditions and open the full profile for each one.">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="w-full sm:w-[280px]">
          <Input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search health issues"
            aria-label="Search health issues"
          />
        </div>
        <span className="text-xs text-[hsl(var(--text-tertiary))]">{resultsLabel}</span>
      </div>

      <CatalogList
        items={items}
        status={status}
        error={error}
        emptyMessage={query.trim() ? "No health issues match this search." : "No health issues available yet."}
        onRetry={reload}
        renderItem={(item) => (
          <Link
            key={item.id}
            to={`/health-issues/${item.id}`}
            className="group rounded-2xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] p-4 text-left transition-colors hover:border-[hsl(var(--border-strong))]"
          >
            <div className="flex items-start justify-between gap-3">
              <div className="space-y-2">
                <p className="text-sm font-semibold text-[hsl(var(--text-primary))]">{item.name}</p>
                {item.aliases && item.aliases.length > 0 && (
                  <p className="text-xs text-[hsl(var(--text-tertiary))]">
                    Also called {item.aliases.slice(0, 2).join(", ")}
                  </p>
                )}
              </div>
              <Badge
                variant="secondary"
                className="border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] text-[hsl(var(--text-secondary))]"
              >
                Issue
              </Badge>
            </div>
          </Link>
        )}
      />
    </CatalogShell>
  );
};

export default HealthIssues;
