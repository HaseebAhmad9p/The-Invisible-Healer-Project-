import { useCallback } from "react";
import { Link, useParams } from "react-router-dom";
import DetailSection from "@/features/catalog/components/DetailSection";
import { useCatalogDetail } from "@/features/catalog/hooks/useCatalogDetail";
import { catalogApi, type DoctorDetail } from "@/features/chat/api/catalogApi";
import CatalogShell from "@/layouts/CatalogShell";
import { Button } from "@/shared/components/ui/button";
import { Skeleton } from "@/shared/components/ui/skeleton";

const DoctorDetailPage = () => {
  const { id } = useParams();
  const fetchDoctor = useCallback((doctorId: string) => catalogApi.getDoctor(doctorId), []);
  const { data, status, error, reload } = useCatalogDetail<DoctorDetail>(id, fetchDoctor);

  const title = data?.name || "Doctor";
  const subtitle = data?.department || "Doctor profile";

  return (
    <CatalogShell
      title={title}
      subtitle={subtitle}
      actions={
        <Button asChild variant="outline" size="sm">
          <Link to="/doctors">Back to list</Link>
        </Button>
      }
    >
      {status === "loading" && (
        <div className="space-y-4">
          <Skeleton className="h-6 w-48" />
          <Skeleton className="h-24 w-full rounded-2xl" />
          <div className="grid gap-4 lg:grid-cols-2">
            <Skeleton className="h-40 w-full rounded-2xl" />
            <Skeleton className="h-40 w-full rounded-2xl" />
          </div>
        </div>
      )}

      {status === "error" && (
        <div className="rounded-2xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] p-6 text-sm text-[hsl(var(--text-secondary))] space-y-3">
          <p>{error || "Unable to load doctor details."}</p>
          <Button variant="outline" size="sm" onClick={reload}>
            Retry
          </Button>
        </div>
      )}

      {status === "loaded" && data && (
        <div className="grid gap-4 lg:grid-cols-2">
          <DetailSection title="Profile">
            <div className="space-y-3">
              {data.photo_url && (
                <img
                  src={data.photo_url}
                  alt={data.name}
                  className="h-28 w-28 rounded-2xl object-cover border border-[hsl(var(--border-subtle))]"
                  loading="lazy"
                />
              )}
              <p className="text-sm font-semibold text-[hsl(var(--text-primary))]">{data.name}</p>
              {data.credentials && <p className="text-xs text-[hsl(var(--text-secondary))]">{data.credentials}</p>}
              {data.intro && <p className="text-sm text-[hsl(var(--text-secondary))]">{data.intro}</p>}
            </div>
          </DetailSection>

          <DetailSection title="Department & Location">
            <div className="space-y-2 text-sm">
              <p className="text-xs text-[hsl(var(--text-tertiary))]">
                Departments: {data.departments && data.departments.length > 0 ? data.departments.join(", ") : "Not listed"}
              </p>
              <p className="text-xs text-[hsl(var(--text-tertiary))]">
                Location: {[data.city, data.country].filter(Boolean).join(", ") || "Not listed"}
              </p>
              <p className="text-xs text-[hsl(var(--text-tertiary))]">
                Experience: {typeof data.years_experience === "number" ? `${data.years_experience} years` : "Not listed"}
              </p>
              <p className="text-xs text-[hsl(var(--text-tertiary))]">
                Languages: {data.languages && data.languages.length > 0 ? data.languages.join(", ") : "Not listed"}
              </p>
            </div>
          </DetailSection>

          <DetailSection title="Health Issues This Doctor Works On">
            {data.health_issues && data.health_issues.length > 0 ? (
              <ul className="space-y-2">
                {data.health_issues.map((issue) => (
                  <li
                    key={issue.id}
                    className="rounded-lg border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] px-3 py-2 text-xs text-[hsl(var(--text-primary))]"
                  >
                    <Link className="font-medium hover:underline" to={`/health-issues/${issue.id}`}>
                      {issue.name}
                    </Link>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-[hsl(var(--text-tertiary))]">No linked health issues listed.</p>
            )}
          </DetailSection>

          <DetailSection title="Consultation">
            <div className="space-y-2 text-sm">
              <p className="text-xs text-[hsl(var(--text-tertiary))]">
                Modes: {data.consultation_modes && data.consultation_modes.length > 0 ? data.consultation_modes.join(", ") : "Not listed"}
              </p>
              <p className="text-xs text-[hsl(var(--text-tertiary))]">
                Fee note: {data.consultation_fee_note || "Not listed"}
              </p>
              {data.booking_url ? (
                <Button asChild size="sm" variant="secondary" className="mt-1">
                  <a href={data.booking_url} target="_blank" rel="noreferrer">
                    Book consultation
                  </a>
                </Button>
              ) : (
                <p className="text-xs text-[hsl(var(--text-tertiary))]">No booking link provided.</p>
              )}
            </div>
          </DetailSection>
        </div>
      )}
    </CatalogShell>
  );
};

export default DoctorDetailPage;
