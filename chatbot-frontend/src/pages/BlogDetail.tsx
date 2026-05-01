import { useCallback } from "react";
import { Link, useParams } from "react-router-dom";
import CatalogShell from "@/layouts/CatalogShell";
import { blogApi, type BlogDetail } from "@/features/chat/api/blogApi";
import { useCatalogDetail } from "@/features/catalog/hooks/useCatalogDetail";
import { Button } from "@/shared/components/ui/button";
import { Skeleton } from "@/shared/components/ui/skeleton";
import { AspectRatio } from "@/shared/components/ui/aspect-ratio";
import DetailSection from "@/features/catalog/components/DetailSection";
import RichContent from "@/features/catalog/components/RichContent";

const formatDate = (value?: string | null) => {
  if (!value) return "";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric", year: "numeric" }).format(parsed);
};

const BlogDetailPage = () => {
  const { id } = useParams();
  const fetchBlog = useCallback((identifier: string) => blogApi.get(identifier), []);
  const { data, status, error, reload } = useCatalogDetail<BlogDetail>(id, fetchBlog);

  const title = data?.title || "Blog";
  const subtitle = data?.category_name || "Blog article";

  return (
    <CatalogShell
      title={title}
      subtitle={subtitle}
      actions={
        <Button asChild variant="outline" size="sm">
          <Link to="/blogs">Back to list</Link>
        </Button>
      }
    >
      {status === "loading" && (
        <div className="space-y-4">
          <Skeleton className="h-8 w-64" />
          <Skeleton className="h-56 w-full rounded-2xl" />
          <div className="grid gap-4 lg:grid-cols-2">
            <Skeleton className="h-32 w-full rounded-2xl" />
            <Skeleton className="h-32 w-full rounded-2xl" />
          </div>
          <Skeleton className="h-48 w-full rounded-2xl" />
        </div>
      )}

      {status === "error" && (
        <div className="rounded-2xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] p-6 text-sm text-[hsl(var(--text-secondary))] space-y-3">
          <p>{error || "Unable to load blog details."}</p>
          <Button variant="outline" size="sm" onClick={reload}>
            Retry
          </Button>
        </div>
      )}

      {status === "loaded" && data && (
        <div className="space-y-6">
          <div className="overflow-hidden rounded-2xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))]">
            <AspectRatio ratio={16 / 9}>
              {data.cover_image_url ? (
                <img
                  src={data.cover_image_url}
                  alt={data.title}
                  className="h-full w-full object-cover"
                  loading="lazy"
                />
              ) : (
                <div className="flex h-full w-full items-center justify-center text-xs text-[hsl(var(--text-tertiary))]">
                  No cover image
                </div>
              )}
            </AspectRatio>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <DetailSection title="Summary">
              <p className="text-sm text-[hsl(var(--text-secondary))]">
                {data.excerpt || "Open the article to review the full content."}
              </p>
            </DetailSection>
            <DetailSection title="Details">
              <div className="space-y-2 text-sm">
                <div className="flex items-center justify-between gap-4">
                  <span className="text-xs text-[hsl(var(--text-tertiary))]">Reading time</span>
                  <span>{data.reading_time_minutes ? `${data.reading_time_minutes} min` : "Not set"}</span>
                </div>
                <div className="flex items-center justify-between gap-4">
                  <span className="text-xs text-[hsl(var(--text-tertiary))]">Updated</span>
                  <span>{formatDate(data.updated_at) || "Not available"}</span>
                </div>
                <div className="flex items-center justify-between gap-4">
                  <span className="text-xs text-[hsl(var(--text-tertiary))]">Category</span>
                  <span>{data.category_name || data.category_id || "General"}</span>
                </div>
                <div className="flex items-center justify-between gap-4">
                  <span className="text-xs text-[hsl(var(--text-tertiary))]">Slug</span>
                  <span className="font-mono text-xs">{data.slug}</span>
                </div>
              </div>
            </DetailSection>
          </div>

          <DetailSection title="Document">
            <RichContent html={data.content_html} text={data.content_text} />
            {!data.content_html && !data.content_text && (
              <p className="text-xs text-[hsl(var(--text-tertiary))]">No document content available yet.</p>
            )}
          </DetailSection>
        </div>
      )}
    </CatalogShell>
  );
};

export default BlogDetailPage;
