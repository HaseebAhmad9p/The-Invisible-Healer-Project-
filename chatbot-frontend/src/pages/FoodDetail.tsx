import { useCallback } from "react";
import { Link, useParams } from "react-router-dom";
import CatalogShell from "@/layouts/CatalogShell";
import { catalogApi, type FoodDetail } from "@/features/chat/api/catalogApi";
import { useCatalogDetail } from "@/features/catalog/hooks/useCatalogDetail";
import DetailSection from "@/features/catalog/components/DetailSection";
import RichContent from "@/features/catalog/components/RichContent";
import { Button } from "@/shared/components/ui/button";
import { Skeleton } from "@/shared/components/ui/skeleton";
import { Badge } from "@/shared/components/ui/badge";

const FoodDetailPage = () => {
  const { id } = useParams();
  const fetchFood = useCallback((foodId: string) => catalogApi.getFood(foodId), []);
  const { data, status, error, reload } = useCatalogDetail<FoodDetail>(id, fetchFood);

  const title = data?.name || "Food";
  const subtitle = data?.category_name || data?.category_id || "Food details";

  const renderList = (items: string[], emptyLabel: string) => {
    if (items.length === 0) {
      return <p className="text-xs text-[hsl(var(--text-tertiary))]">{emptyLabel}</p>;
    }
    return (
      <div className="flex flex-wrap gap-2">
        {items.map((item) => (
          <Badge
            key={item}
            variant="secondary"
            className="border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] text-[hsl(var(--text-secondary))]"
          >
            {item}
          </Badge>
        ))}
      </div>
    );
  };

  return (
    <CatalogShell
      title={title}
      subtitle={subtitle}
      actions={
        <Button asChild variant="outline" size="sm">
          <Link to="/foods">Back to list</Link>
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
            <Skeleton className="h-40 w-full rounded-2xl" />
            <Skeleton className="h-40 w-full rounded-2xl" />
          </div>
        </div>
      )}

      {status === "error" && (
        <div className="rounded-2xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] p-6 text-sm text-[hsl(var(--text-secondary))] space-y-3">
          <p>{error || "Unable to load food details."}</p>
          <Button variant="outline" size="sm" onClick={reload}>
            Retry
          </Button>
        </div>
      )}

      {status === "loaded" && data && (
        <div className="grid gap-4 lg:grid-cols-2">
          <DetailSection title="Overview">
            <p className="text-sm text-[hsl(var(--text-secondary))]">{data.overview || "No overview provided."}</p>
          </DetailSection>

          <DetailSection title="Key Facts">
            <div className="space-y-2 text-sm">
              <div className="flex items-center justify-between gap-4">
                <span className="text-xs text-[hsl(var(--text-tertiary))]">Category</span>
                <span>{data.category_name || data.category_id || "Not set"}</span>
              </div>
              <div className="flex items-center justify-between gap-4">
                <span className="text-xs text-[hsl(var(--text-tertiary))]">Status</span>
                <span>{data.status || "Published"}</span>
              </div>
              <div className="flex items-center justify-between gap-4">
                <span className="text-xs text-[hsl(var(--text-tertiary))]">ID</span>
                <span className="font-mono text-xs">{data.id}</span>
              </div>
            </div>
          </DetailSection>

          <DetailSection title="Benefits">
            {renderList(data.benefits || [], "No benefits listed.")}
          </DetailSection>

          <DetailSection title="Risks">
            {renderList(data.risks || [], "No risks listed.")}
          </DetailSection>

          <DetailSection title="Preparation">
            <div className="space-y-2 text-sm text-[hsl(var(--text-secondary))]">
              <p>{data.preparation_tips || "Preparation tips not provided."}</p>
              <p>{data.serving_suggestions || "Serving suggestions not provided."}</p>
            </div>
          </DetailSection>

          <DetailSection title="Tags">{renderList(data.tags || [], "No tags listed.")}</DetailSection>

          <DetailSection title="Aliases">{renderList(data.aliases || [], "No alternate names listed.")}</DetailSection>

          <DetailSection title="Linked Symptoms">
            {data.linked_symptoms && data.linked_symptoms.length > 0 ? (
              <ul className="space-y-2">
                {data.linked_symptoms.map((item) => (
                  <li
                    key={item.symptom_id}
                    className="rounded-lg border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] px-3 py-2"
                  >
                    <p className="text-sm font-medium text-[hsl(var(--text-primary))]">
                      {item.name || item.symptom_id}
                    </p>
                    <div className="mt-1 flex flex-wrap gap-2 text-[11px] text-[hsl(var(--text-tertiary))]">
                      {item.relationship_type && <span>{item.relationship_type}</span>}
                      {item.priority && <span>Priority: {item.priority}</span>}
                      {item.reason && <span>{item.reason}</span>}
                    </div>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-[hsl(var(--text-tertiary))]">No linked symptoms.</p>
            )}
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

export default FoodDetailPage;
