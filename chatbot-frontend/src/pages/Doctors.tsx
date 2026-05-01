import { useCallback } from "react";
import { Link } from "react-router-dom";
import CatalogList from "@/features/catalog/components/CatalogList";
import { useCatalogList } from "@/features/catalog/hooks/useCatalogList";
import { catalogApi, type DoctorSummary } from "@/features/chat/api/catalogApi";
import CatalogShell from "@/layouts/CatalogShell";
import { Badge } from "@/shared/components/ui/badge";
import { Input } from "@/shared/components/ui/input";

const Doctors = () => {
  const fetchDoctors = useCallback((query?: string) => catalogApi.listDoctors(query, 200), []);
  const { items, status, error, query, setQuery, reload } = useCatalogList<DoctorSummary>(fetchDoctors);

  const resultsLabel =
    status === "loading" ? "Loading..." : status === "loaded" ? `${items.length} results` : "";

  return (
    <CatalogShell title="Doctors" subtitle="Find healthcare professionals by department and health issue.">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="w-full sm:w-[280px]">
          <Input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search doctors"
            aria-label="Search doctors"
          />
        </div>
        <span className="text-xs text-[hsl(var(--text-tertiary))]">{resultsLabel}</span>
      </div>

      <CatalogList
        items={items}
        status={status}
        error={error}
        emptyMessage={query.trim() ? "No doctors match this search." : "No doctors available yet."}
        onRetry={reload}
        renderItem={(doctor) => {
          const healthIssueNames = (doctor.health_issues || []).map((item) => item.name).filter(Boolean);
          return (
            <Link
              key={doctor.id}
              to={`/doctors/${doctor.id}`}
              className="group rounded-2xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] p-4 text-left transition-colors hover:border-[hsl(var(--border-strong))]"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="space-y-2 min-w-0">
                  <div className="flex items-center gap-2">
                    {doctor.photo_url ? (
                      <img
                        src={doctor.photo_url}
                        alt={doctor.name}
                        className="h-10 w-10 rounded-full object-cover border border-[hsl(var(--border-subtle))]"
                        loading="lazy"
                      />
                    ) : (
                      <div className="h-10 w-10 rounded-full border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))]" />
                    )}
                    <p className="text-sm font-semibold text-[hsl(var(--text-primary))] truncate">{doctor.name}</p>
                  </div>
                  <p className="text-xs text-[hsl(var(--text-tertiary))]">{doctor.department || "Department not listed"}</p>
                  {doctor.intro && <p className="text-xs text-[hsl(var(--text-secondary))] line-clamp-2">{doctor.intro}</p>}
                  {healthIssueNames.length > 0 && (
                    <p className="text-xs text-[hsl(var(--text-tertiary))] line-clamp-1">
                      Works on: {healthIssueNames.slice(0, 3).join(", ")}
                    </p>
                  )}
                </div>
                <Badge
                  variant="secondary"
                  className="border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] text-[hsl(var(--text-secondary))]"
                >
                  Doctor
                </Badge>
              </div>
            </Link>
          );
        }}
      />
    </CatalogShell>
  );
};

export default Doctors;
