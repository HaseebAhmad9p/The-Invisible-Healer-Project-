import type { ReactNode } from "react";
import { cn } from "@/lib/utils";
import { Button } from "@/shared/components/ui/button";
import { Skeleton } from "@/shared/components/ui/skeleton";

type LoadStatus = "idle" | "loading" | "loaded" | "error";

type CatalogListProps<T> = {
  items: T[];
  status: LoadStatus;
  error?: string;
  emptyMessage: string;
  onRetry?: () => void;
  renderItem: (item: T) => ReactNode;
  skeletonCount?: number;
  listClassName?: string;
};

const CatalogList = <T,>({
  items,
  status,
  error,
  emptyMessage,
  onRetry,
  renderItem,
  skeletonCount = 6,
  listClassName,
}: CatalogListProps<T>) => {
  if (status === "loading") {
    return (
      <div className={cn("grid gap-3 sm:grid-cols-2 lg:grid-cols-3", listClassName)}>
        {Array.from({ length: skeletonCount }).map((_, index) => (
          <Skeleton key={`catalog-skeleton-${index}`} className="h-24 w-full rounded-2xl" />
        ))}
      </div>
    );
  }

  if (status === "error") {
    return (
      <div className="rounded-2xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] p-6 text-sm text-[hsl(var(--text-secondary))] space-y-3">
        <p>{error || "Unable to load list."}</p>
        {onRetry && (
          <Button variant="outline" size="sm" onClick={onRetry}>
            Retry
          </Button>
        )}
      </div>
    );
  }

  if (items.length === 0) {
    return (
      <div className="rounded-2xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] p-6 text-sm text-[hsl(var(--text-secondary))]">
        {emptyMessage}
      </div>
    );
  }

  return <div className={cn("grid gap-3 sm:grid-cols-2 lg:grid-cols-3", listClassName)}>{items.map(renderItem)}</div>;
};

export default CatalogList;
