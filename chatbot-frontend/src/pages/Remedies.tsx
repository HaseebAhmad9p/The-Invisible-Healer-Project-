import { useCallback } from "react";
import { Link } from "react-router-dom";
import CatalogList from "@/features/catalog/components/CatalogList";
import { useCatalogList } from "@/features/catalog/hooks/useCatalogList";
import { catalogApi, type RemedySummary } from "@/features/chat/api/catalogApi";
import CatalogShell from "@/layouts/CatalogShell";
import { Badge } from "@/shared/components/ui/badge";
import { Input } from "@/shared/components/ui/input";

const Remedies = () => {
  const fetchRemedies = useCallback((query?: string) => catalogApi.listRemedies(query, 200), []);
  const { items, status, error, query, setQuery, reload } = useCatalogList<RemedySummary>(fetchRemedies);

  const resultsLabel =
    status === "loading" ? "Loading..." : status === "loaded" ? `${items.length} results` : "";

  const formatAction = (value?: string) => (value ? value.replace(/_/g, " ") : "General");

  return (
    <CatalogShell title="Remedies" subtitle="Review supportive care options and instructions.">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="w-full sm:w-[280px]">
          <Input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search remedies"
            aria-label="Search remedies"
          />
        </div>
        <span className="text-xs text-[hsl(var(--text-tertiary))]">{resultsLabel}</span>
      </div>

      <CatalogList
        items={items}
        status={status}
        error={error}
        emptyMessage={query.trim() ? "No remedies match this search." : "No remedies available yet."}
        onRetry={reload}
        renderItem={(item) => (
          <Link
            key={item.id}
            to={`/remedies/${item.id}`}
            className="group rounded-2xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] p-4 text-left transition-colors hover:border-[hsl(var(--border-strong))]"
          >
            <div className="flex items-start justify-between gap-3">
              <div className="space-y-2">
                <p className="text-sm font-semibold text-[hsl(var(--text-primary))]">{item.name}</p>
                <p className="text-xs text-[hsl(var(--text-tertiary))]">{formatAction(item.action_type)}</p>
              </div>
              <Badge
                variant="secondary"
                className="border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] text-[hsl(var(--text-secondary))]"
              >
                Remedy
              </Badge>
            </div>
          </Link>
        )}
      />
    </CatalogShell>
  );
};

export default Remedies;
