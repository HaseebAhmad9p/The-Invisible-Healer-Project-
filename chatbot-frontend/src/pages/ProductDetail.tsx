import { useCallback } from "react";
import { Link, useParams } from "react-router-dom";
import DetailSection from "@/features/catalog/components/DetailSection";
import RichContent from "@/features/catalog/components/RichContent";
import { useCatalogDetail } from "@/features/catalog/hooks/useCatalogDetail";
import { catalogApi, type ProductDetail } from "@/features/chat/api/catalogApi";
import CatalogShell from "@/layouts/CatalogShell";
import { Badge } from "@/shared/components/ui/badge";
import { Button } from "@/shared/components/ui/button";
import { Skeleton } from "@/shared/components/ui/skeleton";

const ProductDetailPage = () => {
  const { id } = useParams();
  const fetchProduct = useCallback((productId: string) => catalogApi.getProduct(productId), []);
  const { data, status, error, reload } = useCatalogDetail<ProductDetail>(id, fetchProduct);

  const title = data?.name || "Product";
  const subtitle = data?.brand || data?.category_name || data?.category_id || "Product details";

  const renderLinkedSymptoms = () => {
    const items = data?.linked_symptoms || [];
    if (items.length === 0) {
      return <p className="text-xs text-[hsl(var(--text-tertiary))]">No linked symptoms.</p>;
    }

    return (
      <ul className="space-y-2">
        {items.map((item) => (
          <li
            key={item.symptom_id}
            className="rounded-lg border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] px-3 py-2"
          >
            <p className="text-sm font-medium text-[hsl(var(--text-primary))]">
              {item.name || item.symptom_id}
            </p>
            <div className="mt-1 flex flex-wrap gap-2 text-[11px] text-[hsl(var(--text-tertiary))]">
              {item.priority && <span>Priority: {item.priority}</span>}
              {item.notes && <span>{item.notes}</span>}
            </div>
          </li>
        ))}
      </ul>
    );
  };

  const renderFlags = () => {
    const flags = data?.flags || {};
    const entries = Object.entries(flags).filter(([, value]) => Boolean(value));
    if (entries.length === 0) {
      return <p className="text-xs text-[hsl(var(--text-tertiary))]">No flags enabled.</p>;
    }
    return (
      <div className="flex flex-wrap gap-2">
        {entries.map(([key]) => (
          <Badge
            key={key}
            variant="secondary"
            className="border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] text-[hsl(var(--text-secondary))]"
          >
            {key.replace(/_/g, " ")}
          </Badge>
        ))}
      </div>
    );
  };

  const renderImages = () => {
    const images = data?.image_urls || [];
    if (images.length === 0) {
      return <p className="text-xs text-[hsl(var(--text-tertiary))]">No product images available.</p>;
    }

    return (
      <div className="grid gap-3 sm:grid-cols-2">
        {images.map((url, index) => (
          <div
            key={`${url}-${index}`}
            className="overflow-hidden rounded-xl border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))]"
          >
            <img src={url} alt={`Product ${data?.name || ""}`} className="h-40 w-full object-cover" loading="lazy" />
          </div>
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
          <Link to="/products">Back to list</Link>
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
          <p>{error || "Unable to load product details."}</p>
          <Button variant="outline" size="sm" onClick={reload}>
            Retry
          </Button>
        </div>
      )}

      {status === "loaded" && data && (
        <div className="grid gap-4 lg:grid-cols-2">
          <DetailSection title="Key Facts">
            <div className="space-y-2 text-sm">
              <div className="flex items-center justify-between gap-4">
                <span className="text-xs text-[hsl(var(--text-tertiary))]">Brand</span>
                <span>{data.brand || "Not set"}</span>
              </div>
              <div className="flex items-center justify-between gap-4">
                <span className="text-xs text-[hsl(var(--text-tertiary))]">NPN</span>
                <span>{data.npn || "Not set"}</span>
              </div>
              <div className="flex items-center justify-between gap-4">
                <span className="text-xs text-[hsl(var(--text-tertiary))]">Category</span>
                <span>{data.category_name || data.category_id || "Not set"}</span>
              </div>
              <div className="flex items-center justify-between gap-4">
                <span className="text-xs text-[hsl(var(--text-tertiary))]">ID</span>
                <span className="font-mono text-xs">{data.id}</span>
              </div>
            </div>
          </DetailSection>

          <DetailSection title="Flags">{renderFlags()}</DetailSection>

          <DetailSection title="Images">{renderImages()}</DetailSection>

          <DetailSection title="Formulation">
            {data.formulation && data.formulation.length > 0 ? (
              <ul className="space-y-2 text-sm text-[hsl(var(--text-secondary))]">
                {data.formulation.map((item, index) => (
                  <li
                    key={`${item.ingredient}-${index}`}
                    className="rounded-lg border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] px-3 py-2"
                  >
                    <p className="text-sm font-medium text-[hsl(var(--text-primary))]">{item.ingredient}</p>
                    <p className="text-xs text-[hsl(var(--text-tertiary))]">{item.amount}</p>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-[hsl(var(--text-tertiary))]">No formulation details listed.</p>
            )}
          </DetailSection>

          <DetailSection title="Usage">
            <div className="space-y-2 text-sm text-[hsl(var(--text-secondary))]">
              <p>{data.recommended_dosage || "Recommended dosage not specified."}</p>
              <p>{data.duration_of_use || "Duration of use not specified."}</p>
              <p>{data.directions || "Directions not provided."}</p>
            </div>
          </DetailSection>

          <DetailSection title="Warnings">
            {data.warnings && data.warnings.length > 0 ? (
              <ul className="space-y-2 text-sm text-[hsl(var(--text-secondary))]">
                {data.warnings.map((warning) => (
                  <li
                    key={warning}
                    className="rounded-lg border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] px-3 py-2"
                  >
                    {warning}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-[hsl(var(--text-tertiary))]">No warnings listed.</p>
            )}
          </DetailSection>

          <DetailSection title="Linked Symptoms">{renderLinkedSymptoms()}</DetailSection>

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

export default ProductDetailPage;
