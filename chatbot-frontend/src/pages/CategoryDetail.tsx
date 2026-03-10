import { useCallback } from "react";
import { Link, useParams } from "react-router-dom";
import CatalogShell from "@/layouts/CatalogShell";
import { catalogApi, type CategoryDetail } from "@/features/chat/api/catalogApi";
import { useCatalogDetail } from "@/features/catalog/hooks/useCatalogDetail";
import DetailSection from "@/features/catalog/components/DetailSection";
import RichContent from "@/features/catalog/components/RichContent";
import { Button } from "@/shared/components/ui/button";
import { Skeleton } from "@/shared/components/ui/skeleton";

const CategoryDetailPage = () => {
  const { id } = useParams();
  const fetchCategory = useCallback((categoryId: string) => catalogApi.getCategory(categoryId), []);
  const { data, status, error, reload } = useCatalogDetail<CategoryDetail>(id, fetchCategory);

  const title = data?.name || "Category";
  const subtitle = data?.description || "Category details";

  return (
    <CatalogShell
      title={title}
      subtitle={subtitle}
      actions={
        <Button asChild variant="outline" size="sm">
          <Link to="/categories">Back to list</Link>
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
          <p>{error || "Unable to load category details."}</p>
          <Button variant="outline" size="sm" onClick={reload}>
            Retry
          </Button>
        </div>
      )}

      {status === "loaded" && data && (
        <div className="grid gap-4 lg:grid-cols-2">
          <DetailSection title="Overview">
            <p className="text-sm text-[hsl(var(--text-secondary))]">
              {data.description || "No description available."}
            </p>
          </DetailSection>

          <DetailSection title="Key Facts">
            <div className="space-y-2 text-sm">
              <div className="flex items-center justify-between gap-4">
                <span className="text-xs text-[hsl(var(--text-tertiary))]">Status</span>
                <span>{data.status || "Active"}</span>
              </div>
              <div className="flex items-center justify-between gap-4">
                <span className="text-xs text-[hsl(var(--text-tertiary))]">ID</span>
                <span className="font-mono text-xs">{data.id}</span>
              </div>
            </div>
          </DetailSection>

          <div className="lg:col-span-2">
            <DetailSection title="Documentation">
              <RichContent html={data.content_html} text={data.content_text} />
              {!data.content_html && !data.content_text && (
                <p className="text-xs text-[hsl(var(--text-tertiary))]">No documentation available yet.</p>
              )}
            </DetailSection>
          </div>
        </div>
      )}
    </CatalogShell>
  );
};

export default CategoryDetailPage;
