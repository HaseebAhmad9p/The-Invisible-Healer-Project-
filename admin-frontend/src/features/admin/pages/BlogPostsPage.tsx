import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AdminShell from "@/layouts/AdminShell";
import { adminApi } from "../api/adminApi";
import { getErrorMessage } from "../utils/errorMessage";
import { cn } from "@/lib/utils";
import type { BlogPost, BlogPostStatus, BlogPostVisibility } from "../types";
import { Badge } from "@/shared/components/ui/badge";
import { Button } from "@/shared/components/ui/button";
import { Input } from "@/shared/components/ui/input";
import { toast } from "@/shared/components/ui/sonner";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/shared/components/ui/alert-dialog";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/shared/components/ui/dropdown-menu";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/shared/components/ui/select";
import {
  FileText,
  LayoutGrid,
  List,
  Loader2,
  MoreHorizontal,
  Plus,
  RefreshCw,
  Search,
} from "lucide-react";

type ViewMode = "grid" | "list";
type SortMode = "recent" | "oldest" | "title";

const statusOptions: BlogPostStatus[] = ["draft", "published", "archived"];

const sortOptions: { value: SortMode; label: string }[] = [
  { value: "recent", label: "Most recent" },
  { value: "oldest", label: "Oldest" },
  { value: "title", label: "Title A-Z" },
];

const statusBadgeStyles: Record<BlogPostStatus, string> = {
  draft: "bg-warning/20 text-warning border-warning/30",
  published: "bg-success/20 text-success border-success/30",
  archived: "bg-muted/60 text-muted-foreground border-muted/60",
};

const visibilityBadgeStyles: Record<BlogPostVisibility, string> = {
  public: "bg-secondary/60 text-secondary-foreground border-secondary/40",
  unlisted: "bg-muted/60 text-muted-foreground border-muted/60",
};

const formatUpdatedDate = (value?: string) => {
  if (!value) return "Unknown";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Unknown";
  return date.toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
};

type NotebookCardProps = {
  post: BlogPost;
  viewMode: ViewMode;
  onOpen: (post: BlogPost) => void;
  onPublish: (post: BlogPost) => void;
  onUnpublish: (post: BlogPost) => void;
  onDelete: (post: BlogPost) => void;
};

const NotebookCard = ({ post, viewMode, onOpen, onPublish, onUnpublish, onDelete }: NotebookCardProps) => {
  const updatedAt = formatUpdatedDate(post.metadata?.last_updated);
  const readingTime = post.reading_time_minutes ? `${post.reading_time_minutes} min read` : null;
  const visibilityLabel = post.visibility === "unlisted" ? "Private" : "Public";

  const statusStyle = statusBadgeStyles[post.status];
  const visibilityStyle = visibilityBadgeStyles[post.visibility];

  const iconStyle =
    post.status === "published"
      ? "bg-success/20 text-success"
      : post.status === "archived"
        ? "bg-muted/60 text-muted-foreground"
        : "bg-warning/20 text-warning";

  return (
    <div
      role="button"
      tabIndex={0}
      onClick={() => onOpen(post)}
      onKeyDown={(event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          onOpen(post);
        }
      }}
      className={cn(
        "group rounded-xl border border-border bg-card/90 p-4 text-left shadow-sm transition hover:border-primary/30 hover:shadow-md",
        viewMode === "list" ? "flex items-center justify-between gap-4" : "space-y-4",
      )}
    >
      <div className={cn("flex items-start gap-3", viewMode === "list" && "flex-1 min-w-0")}
        >
        {viewMode === "grid" ? (
          <div className="w-full space-y-3">
            <div className="relative h-28 w-full overflow-hidden rounded-lg bg-muted/40">
              {post.cover_image_url ? (
                <img
                  src={post.cover_image_url}
                  alt={post.title}
                  className="h-full w-full object-cover"
                  loading="lazy"
                />
              ) : (
                <div className="flex h-full w-full items-center justify-center text-muted-foreground">
                  <FileText className="h-5 w-5" />
                </div>
              )}
            </div>
            <div className="flex items-start gap-3">
              <div className={cn("flex h-9 w-9 shrink-0 items-center justify-center rounded-lg", iconStyle)}>
                <FileText className="h-4 w-4" />
              </div>
              <div className="min-w-0 space-y-1">
                <p className="text-base font-semibold text-foreground leading-snug line-clamp-2">
                  {post.title || "Untitled notebook"}
                </p>
                <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                  <span>{updatedAt}</span>
                  {readingTime && (
                    <>
                      <span className="h-1 w-1 rounded-full bg-muted-foreground/60" />
                      <span>{readingTime}</span>
                    </>
                  )}
                </div>
              </div>
            </div>
          </div>
        ) : (
          <>
            <div className="flex items-start gap-3 min-w-0">
              <div className="relative h-12 w-12 overflow-hidden rounded-lg bg-muted/40">
                {post.cover_image_url ? (
                  <img
                    src={post.cover_image_url}
                    alt={post.title}
                    className="h-full w-full object-cover"
                    loading="lazy"
                  />
                ) : (
                  <div className="flex h-full w-full items-center justify-center text-muted-foreground">
                    <FileText className="h-4 w-4" />
                  </div>
                )}
              </div>
              <div className="min-w-0 space-y-1">
                <p className="text-base font-semibold text-foreground leading-snug line-clamp-1">
                  {post.title || "Untitled notebook"}
                </p>
                <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                  <span>{updatedAt}</span>
                  {readingTime && (
                    <>
                      <span className="h-1 w-1 rounded-full bg-muted-foreground/60" />
                      <span>{readingTime}</span>
                    </>
                  )}
                </div>
              </div>
            </div>
          </>
        )}
      </div>

      <div className={cn("flex items-center gap-3", viewMode === "list" ? "" : "justify-between")}
        >
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="outline" className={cn("capitalize text-xs", statusStyle)}>
            {post.status}
          </Badge>
          <Badge variant="outline" className={cn("text-xs", visibilityStyle)}>
            {visibilityLabel}
          </Badge>
        </div>

        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button
              variant="ghost"
              size="icon"
              className="h-8 w-8 text-muted-foreground hover:text-foreground"
              onClick={(event) => event.stopPropagation()}
            >
              <MoreHorizontal className="h-4 w-4" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" onClick={(event) => event.stopPropagation()}>
            <DropdownMenuItem onClick={() => onOpen(post)}>Edit</DropdownMenuItem>
            {post.status === "draft" && (
              <DropdownMenuItem onClick={() => onPublish(post)}>Publish</DropdownMenuItem>
            )}
            {post.status === "published" && (
              <DropdownMenuItem onClick={() => onUnpublish(post)}>Unpublish</DropdownMenuItem>
            )}
            <DropdownMenuSeparator />
            <DropdownMenuItem className="text-destructive" onClick={() => onDelete(post)}>
              Delete
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </div>
  );
};

type CreateNotebookCardProps = {
  viewMode: ViewMode;
  onCreate: () => void;
};

const CreateNotebookCard = ({ viewMode, onCreate }: CreateNotebookCardProps) => {
  return (
    <button
      type="button"
      onClick={onCreate}
      className={cn(
        "group rounded-xl border border-dashed border-border bg-card/50 p-6 text-left transition hover:border-primary/40 hover:bg-card",
        viewMode === "list"
          ? "flex items-center justify-between gap-4"
          : "flex flex-col items-center justify-center text-center min-h-[160px]",
      )}
    >
      <div className={cn("flex items-center gap-3", viewMode !== "list" && "flex-col")}>
        <div className="flex h-10 w-10 items-center justify-center rounded-full bg-secondary/60 text-foreground">
          <Plus className="h-5 w-5" />
        </div>
        <div>
          <p className="text-sm font-semibold text-foreground">Create new notebook</p>
          <p className="text-xs text-muted-foreground">Start a new knowledge space</p>
        </div>
      </div>
    </button>
  );
};

const BlogPostsPage = () => {
  const navigate = useNavigate();
  const [blogPosts, setBlogPosts] = useState<BlogPost[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [sortBy, setSortBy] = useState<SortMode>("recent");
  const [viewMode, setViewMode] = useState<ViewMode>("grid");
  const [deleteTarget, setDeleteTarget] = useState<BlogPost | null>(null);

  const loadData = async () => {
    setIsLoading(true);
    try {
      const blogPostsData = await adminApi.listBlogPosts();
      setBlogPosts(blogPostsData);
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to load notebooks"));
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const filteredPosts = useMemo(() => {
    let result = blogPosts;
    if (statusFilter !== "all") {
      result = result.filter((post) => post.status === statusFilter);
    }
    if (searchTerm.trim()) {
      const query = searchTerm.trim().toLowerCase();
      result = result.filter(
        (post) =>
          post.id.toLowerCase().includes(query) ||
          post.title.toLowerCase().includes(query) ||
          post.slug.toLowerCase().includes(query),
      );
    }
    return result;
  }, [blogPosts, searchTerm, statusFilter]);

  const sortedPosts = useMemo(() => {
    const data = [...filteredPosts];
    const getTime = (post: BlogPost) => {
      const value = post.metadata?.last_updated;
      const date = value ? new Date(value) : null;
      return date && !Number.isNaN(date.getTime()) ? date.getTime() : 0;
    };

    switch (sortBy) {
      case "oldest":
        data.sort((a, b) => getTime(a) - getTime(b));
        break;
      case "title":
        data.sort((a, b) => a.title.localeCompare(b.title));
        break;
      case "recent":
      default:
        data.sort((a, b) => getTime(b) - getTime(a));
        break;
    }

    return data;
  }, [filteredPosts, sortBy]);

  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      const result = await adminApi.deleteBlogPost(deleteTarget.id);
      setBlogPosts((prev) => prev.filter((post) => post.id !== deleteTarget.id));
      toast(result?.message ?? "Deleted");
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to delete"));
    } finally {
      setDeleteTarget(null);
    }
  };

  const handlePublish = async (post: BlogPost) => {
    try {
      const updated = await adminApi.publishBlogPost(post.id);
      setBlogPosts((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));
      toast("Published");
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to publish"));
    }
  };

  const handleUnpublish = async (post: BlogPost) => {
    try {
      const updated = await adminApi.unpublishBlogPost(post.id);
      setBlogPosts((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));
      toast("Unpublished");
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to unpublish"));
    }
  };

  return (
    <AdminShell
      title="My notebooks"
      description="Create and manage notebooks that power your blog content."
      actions={
        <div className="flex items-center gap-2">
          <Button variant="outline" asChild>
            <Link to="/">Back</Link>
          </Button>
        </div>
      }
    >
      <div className="space-y-6">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="w-full lg:max-w-md">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
              <Input
                placeholder="Search notebooks..."
                value={searchTerm}
                onChange={(event) => setSearchTerm(event.target.value)}
                className="pl-9 bg-secondary/50"
              />
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 justify-start lg:justify-end">
            <Select value={statusFilter} onValueChange={setStatusFilter}>
              <SelectTrigger className="h-9 w-[150px]">
                <SelectValue placeholder="All statuses" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All statuses</SelectItem>
                {statusOptions.map((status) => (
                  <SelectItem key={status} value={status}>
                    {status}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            <Select value={sortBy} onValueChange={(value) => setSortBy(value as SortMode)}>
              <SelectTrigger className="h-9 w-[160px]">
                <SelectValue placeholder="Most recent" />
              </SelectTrigger>
              <SelectContent>
                {sortOptions.map((option) => (
                  <SelectItem key={option.value} value={option.value}>
                    {option.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            <div className="inline-flex items-center rounded-md border border-border bg-background/40 p-1">
              <Button
                type="button"
                variant="ghost"
                size="icon"
                className={cn(
                  "h-8 w-8",
                  viewMode === "grid" && "bg-secondary text-foreground shadow-sm",
                )}
                onClick={() => setViewMode("grid")}
                aria-pressed={viewMode === "grid"}
              >
                <LayoutGrid className="h-4 w-4" />
              </Button>
              <Button
                type="button"
                variant="ghost"
                size="icon"
                className={cn(
                  "h-8 w-8",
                  viewMode === "list" && "bg-secondary text-foreground shadow-sm",
                )}
                onClick={() => setViewMode("list")}
                aria-pressed={viewMode === "list"}
              >
                <List className="h-4 w-4" />
              </Button>
            </div>

            <Button variant="outline" onClick={loadData} disabled={isLoading}>
              <RefreshCw className={cn("mr-2 h-4 w-4", isLoading && "animate-spin")} />
              Refresh
            </Button>
            <Button onClick={() => navigate("/blog-posts/new")}>Create new</Button>
          </div>
        </div>

        <div
          className={cn(
            viewMode === "grid"
              ? "grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-4"
              : "flex flex-col gap-3",
          )}
        >
          <CreateNotebookCard viewMode={viewMode} onCreate={() => navigate("/blog-posts/new")} />

          {isLoading && (
            <div className="col-span-full">
              <div className="flex items-center justify-center gap-2 rounded-xl border border-border bg-card/90 p-6 text-sm text-muted-foreground">
                <Loader2 className="h-4 w-4 animate-spin" />
                Loading notebooks...
              </div>
            </div>
          )}

          {!isLoading && sortedPosts.length === 0 && (
            <div className="col-span-full">
              <div className="rounded-xl border border-border bg-card/90 p-8 text-center">
                <p className="text-base font-semibold text-foreground">No notebooks yet</p>
                <p className="mt-2 text-sm text-muted-foreground">
                  Create your first entry to get started.
                </p>
                <Button className="mt-4" onClick={() => navigate("/blog-posts/new")}>Create new</Button>
              </div>
            </div>
          )}

          {!isLoading &&
            sortedPosts.map((post) => (
              <NotebookCard
                key={post.id}
                post={post}
                viewMode={viewMode}
                onOpen={(item) => navigate(`/blog-posts/${item.id}`)}
                onPublish={handlePublish}
                onUnpublish={handleUnpublish}
                onDelete={setDeleteTarget}
              />
            ))}
        </div>
      </div>

      <AlertDialog
        open={Boolean(deleteTarget)}
        onOpenChange={(open) => {
          if (!open) setDeleteTarget(null);
        }}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete notebook</AlertDialogTitle>
            <AlertDialogDescription>
              This will permanently remove "{deleteTarget?.title ?? "this entry"}". This cannot be undone.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleDelete}>Delete</AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </AdminShell>
  );
};

export default BlogPostsPage;
