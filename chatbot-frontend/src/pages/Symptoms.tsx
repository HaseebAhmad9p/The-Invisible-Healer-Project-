import { useCallback } from "react";
import { Link } from "react-router-dom";
import CatalogList from "@/features/catalog/components/CatalogList";
import { useCatalogList } from "@/features/catalog/hooks/useCatalogList";
import { catalogApi, type SymptomSummary } from "@/features/chat/api/catalogApi";
import CatalogShell from "@/layouts/CatalogShell";
import { Badge } from "@/shared/components/ui/badge";
import { Input } from "@/shared/components/ui/input";

const Symptoms = () => {
  const fetchSymptoms = useCallback((query?: string) => catalogApi.listSymptoms(query, 200), []);
  const { items, status, error, query, setQuery, reload } = useCatalogList<SymptomSummary>(fetchSymptoms);

  const resultsLabel =
    status === "loading" ? "Loading..." : status === "loaded" ? `${items.length} results` : "";

  return (
    <CatalogShell title="Symptoms" subtitle="Explore reported signs and sensations.">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="w-full sm:w-[280px]">
          <Input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search symptoms"
            aria-label="Search symptoms"
          />
        </div>
        <span className="text-xs text-[hsl(var(--text-tertiary))]">{resultsLabel}</span>
      </div>

      <CatalogList
        items={items}
        status={status}
        error={error}
        emptyMessage={query.trim() ? "No symptoms match this search." : "No symptoms available yet."}
        onRetry={reload}
        renderItem={(item) => (
          <Link
            key={item.id}
            to={`/symptoms/${item.id}`}
            className="group rounded-2xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] p-4 text-left transition-colors hover:border-[hsl(var(--border-strong))]"
          >
            <div className="flex items-start justify-between gap-3">
              <div className="space-y-2">
                <p className="text-sm font-semibold text-[hsl(var(--text-primary))]">{item.name}</p>
                {item.synonyms && item.synonyms.length > 0 && (
                  <p className="text-xs text-[hsl(var(--text-tertiary))]">
                    Synonyms: {item.synonyms.slice(0, 2).join(", ")}
                  </p>
                )}
              </div>
              <Badge
                variant="secondary"
                className="border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] text-[hsl(var(--text-secondary))]"
              >
                Symptom
              </Badge>
            </div>
          </Link>
        )}
      />
    </CatalogShell>
  );
};

export default Symptoms;
