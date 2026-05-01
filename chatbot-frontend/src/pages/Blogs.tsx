import { useCallback } from "react";
import { Link } from "react-router-dom";
import CatalogList from "@/features/catalog/components/CatalogList";
import { useCatalogList } from "@/features/catalog/hooks/useCatalogList";
import { blogApi, type BlogSummary } from "@/features/chat/api/blogApi";
import CatalogShell from "@/layouts/CatalogShell";
import { Input } from "@/shared/components/ui/input";
import { Badge } from "@/shared/components/ui/badge";
import { AspectRatio } from "@/shared/components/ui/aspect-ratio";

const formatDate = (value?: string | null) => {
  if (!value) return "";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric", year: "numeric" }).format(parsed);
};

const Blogs = () => {
  const fetchBlogs = useCallback((query?: string) => blogApi.list(query, 50), []);
  const { items, status, error, query, setQuery, reload } = useCatalogList<BlogSummary>(fetchBlogs);

  const resultsLabel =
    status === "loading" ? "Loading..." : status === "loaded" ? `${items.length} results` : "";

  return (
    <CatalogShell title="Blogs" subtitle="Read the latest guidance and deep dives from Invisible Healer.">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="w-full sm:w-[280px]">
          <Input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search blogs"
            aria-label="Search blogs"
          />
        </div>
        <span className="text-xs text-[hsl(var(--text-tertiary))]">{resultsLabel}</span>
      </div>

      <CatalogList
        items={items}
        status={status}
        error={error}
        emptyMessage={query.trim() ? "No blogs match this search." : "No blogs available yet."}
        onRetry={reload}
        skeletonCount={4}
        listClassName="grid gap-4 sm:grid-cols-2 lg:grid-cols-2"
        renderItem={(item) => {
          const target = item.slug || item.id;
          return (
            <Link
              key={item.id}
              to={`/blogs/${target}`}
              className="group overflow-hidden rounded-2xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] transition-colors hover:border-[hsl(var(--border-strong))]"
            >
              <div className="relative">
                <AspectRatio ratio={16 / 9}>
                  {item.cover_image_url ? (
                    <img
                      src={item.cover_image_url}
                      alt={item.title}
                      className="h-full w-full object-cover"
                      loading="lazy"
                    />
                  ) : (
                    <div className="flex h-full w-full items-center justify-center bg-[hsl(var(--surface-800))] text-xs text-[hsl(var(--text-tertiary))]">
                      No cover image
                    </div>
                  )}
                </AspectRatio>
              </div>
              <div className="space-y-3 p-4">
                <div className="flex items-center justify-between gap-2 text-xs text-[hsl(var(--text-tertiary))]">
                  <Badge
                    variant="secondary"
                    className="border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] text-[hsl(var(--text-secondary))]"
                  >
                    Blog
                  </Badge>
                  {item.reading_time_minutes && <span>{item.reading_time_minutes} min read</span>}
                </div>
                <div className="space-y-1">
                  <h3 className="text-base font-semibold text-[hsl(var(--text-primary))]">{item.title}</h3>
                  <p className="text-sm text-[hsl(var(--text-secondary))]">
                    {item.excerpt || "Open to read the full article."}
                  </p>
                </div>
                <div className="flex items-center justify-between text-xs text-[hsl(var(--text-tertiary))]">
                  <span>{item.category_name || "General"}</span>
                  <span>{formatDate(item.updated_at)}</span>
                </div>
              </div>
            </Link>
          );
        }}
      />
    </CatalogShell>
  );
};

export default Blogs;
