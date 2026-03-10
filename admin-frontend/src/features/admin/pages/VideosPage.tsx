import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import AdminShell from "@/layouts/AdminShell";
import MultiSelect from "../components/MultiSelect";
import { adminApi } from "../api/adminApi";
import { getErrorMessage } from "../utils/errorMessage";
import { getValidationMessage } from "../utils/validationMessage";
import type {
  Video,
  VideoPayload,
  VideoStatus,
  VideoSourceType,
  BlogSource,
  Category,
  HealthIssue,
  Symptom,
} from "../types";
import { Button } from "@/shared/components/ui/button";
import { Input } from "@/shared/components/ui/input";
import { Textarea } from "@/shared/components/ui/textarea";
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
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/shared/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/shared/components/ui/table";

const statusOptions: VideoStatus[] = ["draft", "published", "archived"];
const sourceTypeOptions: VideoSourceType[] = ["youtube", "vimeo", "self_hosted"];

const createEmptySource = (): BlogSource => ({
  title: "",
  publisher: "",
  url: "",
  date: "",
});

type FormErrors = Partial<Record<keyof VideoPayload | "sources", string>>;

type VideoFormState = {
  id: string;
  title: string;
  slug: string;
  description: string;
  source_type: VideoSourceType;
  source_url: string;
  embed_url: string;
  thumbnail_url: string;
  duration_seconds: number | null;
  transcript_text: string;
  status: VideoStatus;
  category_id: string;
  health_issue_ids: string[];
  symptom_ids: string[];
  tags: string[];
  sources: BlogSource[];
  medical_disclaimer: string;
  created_by_user_id: string;
};

const DEFAULT_DISCLAIMER =
  "This video is for educational purposes only and is not a substitute for professional medical advice, diagnosis, or treatment. Always seek the advice of your physician or other qualified health provider with any questions you may have regarding a medical condition.";

const createEmptyForm = (): VideoFormState => ({
  id: "",
  title: "",
  slug: "",
  description: "",
  source_type: "youtube",
  source_url: "",
  embed_url: "",
  thumbnail_url: "",
  duration_seconds: null,
  transcript_text: "",
  status: "draft",
  category_id: "",
  health_issue_ids: [],
  symptom_ids: [],
  tags: [],
  sources: [],
  medical_disclaimer: DEFAULT_DISCLAIMER,
  created_by_user_id: "",
});

const generateSlug = (title: string): string => {
  return title
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9\s-]/g, "")
    .replace(/\s+/g, "-")
    .replace(/-+/g, "-")
    .replace(/^-|-$/g, "");
};

const inferSourceTypeFromUrl = (url: string): VideoSourceType => {
  const normalized = url.toLowerCase();
  if (normalized.includes("youtube.com") || normalized.includes("youtu.be")) {
    return "youtube";
  }
  if (normalized.includes("vimeo.com")) {
    return "vimeo";
  }
  return "self_hosted";
};

const formatDuration = (seconds: number | null): string => {
  if (!seconds) return "—";
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${mins}:${secs.toString().padStart(2, "0")}`;
};

const VideosPage = () => {
  const [videos, setVideos] = useState<Video[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [healthIssues, setHealthIssues] = useState<HealthIssue[]>([]);
  const [symptoms, setSymptoms] = useState<Symptom[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("all");
  const [sourceTypeFilter, setSourceTypeFilter] = useState<string>("all");
  const [formState, setFormState] = useState<VideoFormState>(createEmptyForm());
  const [tagsText, setTagsText] = useState("");
  const [errors, setErrors] = useState<FormErrors>({});
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Video | null>(null);
  const [isSaving, setIsSaving] = useState(false);

  const isEditing = Boolean(selectedId);

  const categoryMap = useMemo(() => {
    return new Map(categories.map((category) => [category.id, category.name]));
  }, [categories]);

  const healthIssueMap = useMemo(() => {
    return new Map(healthIssues.map((healthIssue) => [healthIssue.id, healthIssue.name]));
  }, [healthIssues]);

  const filteredVideos = useMemo(() => {
    let result = videos;
    if (statusFilter !== "all") {
      result = result.filter((video) => video.status === statusFilter);
    }
    if (sourceTypeFilter !== "all") {
      result = result.filter((video) => video.source_type === sourceTypeFilter);
    }
    if (searchTerm.trim()) {
      const query = searchTerm.trim().toLowerCase();
      result = result.filter(
        (video) =>
          video.id.toLowerCase().includes(query) ||
          video.title.toLowerCase().includes(query) ||
          video.slug.toLowerCase().includes(query),
      );
    }
    return result;
  }, [videos, searchTerm, statusFilter, sourceTypeFilter]);

  useEffect(() => {
    if (isEditing) return;
    const generated = generateSlug(formState.title);
    if (generated !== formState.slug) {
      setFormState((prev) => ({ ...prev, slug: generated }));
    }
  }, [formState.title, isEditing, formState.slug]);

  const loadData = async () => {
    setIsLoading(true);
    try {
      const [videosData, categoriesData, healthIssuesData, symptomsData] = await Promise.all([
        adminApi.listVideos(),
        adminApi.listCategories(),
        adminApi.listHealthIssues(),
        adminApi.listSymptoms(),
      ]);
      setVideos(videosData);
      setCategories(categoriesData);
      setHealthIssues(healthIssuesData);
      setSymptoms(symptomsData);
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to load data"));
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const resetForm = () => {
    setFormState(createEmptyForm());
    setTagsText("");
    setErrors({});
    setSelectedId(null);
  };

  const handleEdit = (video: Video) => {
    setSelectedId(video.id);
    setFormState({
      id: video.id,
      title: video.title,
      slug: video.slug,
      description: video.description ?? "",
      source_type: video.source_type,
      source_url: video.source_url,
      embed_url: video.embed_url ?? "",
      thumbnail_url: video.thumbnail_url ?? "",
      duration_seconds: video.duration_seconds ?? null,
      transcript_text: video.transcript_text ?? "",
      status: video.status,
      category_id: video.category_id ?? "",
      health_issue_ids: video.health_issue_ids,
      symptom_ids: video.symptom_ids,
      tags: video.tags,
      sources: video.sources,
      medical_disclaimer: video.medical_disclaimer,
      created_by_user_id: video.created_by_user_id ?? "",
    });
    setTagsText(video.tags.join(", "));
    setErrors({});
  };

  const addSource = () => {
    setFormState((prev) => ({
      ...prev,
      sources: [...prev.sources, createEmptySource()],
    }));
  };

  const updateSource = (index: number, patch: Partial<BlogSource>) => {
    setFormState((prev) => ({
      ...prev,
      sources: prev.sources.map((item, idx) => (idx === index ? { ...item, ...patch } : item)),
    }));
  };

  const removeSource = (index: number) => {
    setFormState((prev) => ({
      ...prev,
      sources: prev.sources.filter((_, idx) => idx !== index),
    }));
  };

  const validateForm = (payload: VideoPayload): FormErrors => {
    const nextErrors: FormErrors = {};
    if (!payload.source_url.trim()) {
      nextErrors.source_url = "Source URL is required";
    }
    if ((payload.health_issue_ids || []).length === 0) {
      nextErrors.health_issue_ids = "Link at least one health issue";
    }
    if (!payload.slug.trim()) {
      nextErrors.slug = "Slug is required";
    } else if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(payload.slug)) {
      nextErrors.slug = "Slug must be lowercase with hyphens only";
    }
    return nextErrors;
  };

  const handleSave = async () => {
    const tags = tagsText
      .split(",")
      .map((value) => value.trim())
      .filter(Boolean);

    const normalizedSourceUrl = formState.source_url.trim();
    const primaryHealthIssueName =
      healthIssues.find((issue) => issue.id === formState.health_issue_ids[0])?.name?.trim() || "";
    const computedTitle =
      formState.title.trim() || (primaryHealthIssueName ? `${primaryHealthIssueName} Overview Video` : "Condition Overview Video");
    const computedSlug = formState.slug.trim() || generateSlug(computedTitle) || "condition-overview-video";
    const computedSourceType = inferSourceTypeFromUrl(normalizedSourceUrl);

    const payload: VideoPayload = {
      ...formState,
      title: computedTitle,
      slug: computedSlug,
      source_type: computedSourceType,
      source_url: normalizedSourceUrl,
      tags,
      category_id: formState.category_id || undefined,
      description: formState.description || undefined,
      embed_url: formState.embed_url || undefined,
      thumbnail_url: formState.thumbnail_url || undefined,
      duration_seconds: formState.duration_seconds ?? undefined,
      transcript_text: formState.transcript_text || undefined,
      created_by_user_id: formState.created_by_user_id || undefined,
    };

    const validationErrors = validateForm(payload);
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) {
      toast(getValidationMessage(validationErrors));
      return;
    }

    setIsSaving(true);
    try {
      if (isEditing && selectedId) {
        const updated = await adminApi.updateVideo(selectedId, payload);
        setVideos((prev) => prev.map((video) => (video.id === updated.id ? updated : video)));
        toast("Saved");
      } else {
        const created = await adminApi.createVideo(payload);
        setVideos((prev) => [...prev, created]);
        setSelectedId(created.id);
        setFormState((prev) => ({ ...prev, id: created.id }));
        toast("Created");
      }
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to save"));
    } finally {
      setIsSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      const result = await adminApi.deleteVideo(deleteTarget.id);
      setVideos((prev) => prev.filter((video) => video.id !== deleteTarget.id));
      if (selectedId === deleteTarget.id) {
        resetForm();
      }
      toast(result?.message ?? "Deleted");
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to delete"));
    } finally {
      setDeleteTarget(null);
    }
  };

  const handlePublish = async (video: Video) => {
    try {
      const updated = await adminApi.publishVideo(video.id);
      setVideos((prev) => prev.map((v) => (v.id === updated.id ? updated : v)));
      toast("Published");
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to publish"));
    }
  };

  const handleUnpublish = async (video: Video) => {
    try {
      const updated = await adminApi.unpublishVideo(video.id);
      setVideos((prev) => prev.map((v) => (v.id === updated.id ? updated : v)));
      toast("Unpublished");
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to unpublish"));
    }
  };

  return (
    <AdminShell
      title="Videos"
      description="Manage informative health videos with transcripts and linking."
      actions={
        <div className="flex items-center gap-2">
          <Button variant="outline" asChild>
            <Link to="/">Back</Link>
          </Button>
        </div>
      }
    >
      <div className="card-premium p-6 space-y-6">
        <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
          <div className="flex flex-1 items-center gap-3 flex-wrap">
            <Input
              placeholder="Search by title or slug"
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
              className="max-w-md"
            />
            <Select value={statusFilter} onValueChange={setStatusFilter}>
              <SelectTrigger className="w-[130px]">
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
            <Select value={sourceTypeFilter} onValueChange={setSourceTypeFilter}>
              <SelectTrigger className="w-[130px]">
                <SelectValue placeholder="All sources" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All sources</SelectItem>
                {sourceTypeOptions.map((type) => (
                  <SelectItem key={type} value={type}>
                    {type}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Button variant="outline" onClick={loadData} disabled={isLoading}>
              Refresh
            </Button>
          </div>
          <Button onClick={resetForm}>+ Add Video</Button>
        </div>

        <div className="rounded-[16px] border border-[hsl(var(--stroke-200))] overflow-hidden">
          <Table>
            <TableHeader>
              <TableRow className="bg-[hsl(var(--surface-2))]">
                <TableHead>Title</TableHead>
                <TableHead>Source</TableHead>
                <TableHead>Duration</TableHead>
                <TableHead>Category</TableHead>
                <TableHead>Linked Health Issues</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredVideos.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={7} className="text-center text-sm text-[hsl(var(--text-tertiary))]">
                    {isLoading ? "Loading videos..." : "No videos found"}
                  </TableCell>
                </TableRow>
              ) : (
                filteredVideos.map((video) => (
                  <TableRow key={video.id}>
                    <TableCell className="text-sm text-[hsl(var(--text-primary))] max-w-[200px] truncate">
                      {video.title}
                    </TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-secondary))]">
                      <span className="px-2 py-1 rounded bg-[hsl(var(--surface-600))] text-xs">
                        {video.source_type}
                      </span>
                    </TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-secondary))]">
                      {formatDuration(video.duration_seconds ?? null)}
                    </TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-secondary))]">
                      {video.category_id ? categoryMap.get(video.category_id) ?? video.category_id : "—"}
                    </TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-secondary))]">
                      {(video.health_issue_ids || []).length === 0 ? (
                        "—"
                      ) : (
                        <div className="flex flex-wrap gap-1">
                          {(video.health_issue_ids || []).slice(0, 3).map((healthIssueId) => (
                            <span
                              key={`${video.id}-${healthIssueId}`}
                              className="rounded px-2 py-0.5 text-xs bg-[hsl(var(--surface-600))] text-[hsl(var(--text-primary))]"
                              title={healthIssueMap.get(healthIssueId) ?? healthIssueId}
                            >
                              {healthIssueMap.get(healthIssueId) ?? healthIssueId}
                            </span>
                          ))}
                          {(video.health_issue_ids || []).length > 3 && (
                            <span className="rounded px-2 py-0.5 text-xs bg-[hsl(var(--surface-600))] text-[hsl(var(--text-secondary))]">
                              +{(video.health_issue_ids || []).length - 3}
                            </span>
                          )}
                        </div>
                      )}
                    </TableCell>
                    <TableCell>
                      <span
                        className={`text-xs uppercase tracking-wide px-2 py-1 rounded ${
                          video.status === "published"
                            ? "bg-green-500/20 text-green-400"
                            : video.status === "archived"
                              ? "bg-gray-500/20 text-gray-400"
                              : "bg-yellow-500/20 text-yellow-400"
                        }`}
                      >
                        {video.status}
                      </span>
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="inline-flex gap-2">
                        {video.status === "draft" && (
                          <Button size="sm" variant="outline" onClick={() => handlePublish(video)}>
                            Publish
                          </Button>
                        )}
                        {video.status === "published" && (
                          <Button size="sm" variant="outline" onClick={() => handleUnpublish(video)}>
                            Unpublish
                          </Button>
                        )}
                        <Button size="sm" variant="outline" onClick={() => handleEdit(video)}>
                          Edit
                        </Button>
                        <Button size="sm" variant="destructive" onClick={() => setDeleteTarget(video)}>
                          Delete
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </div>
      </div>

      <div className="card-premium p-6 space-y-6">
        <div className="flex flex-col gap-1">
          <p className="text-sm text-[hsl(var(--text-secondary))]">
            {isEditing ? `Editing ${formState.id}` : "Create a new video"}
          </p>
          <h3 className="text-[20px] font-semibold text-[hsl(var(--text-primary))]">Video Details</h3>
          <p className="text-xs text-[hsl(var(--text-tertiary))]">
            Quick add: link a health issue + paste video URL. Title, slug, and source type auto-fill on save.
          </p>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Title (optional)</label>
            <Input
              value={formState.title}
              onChange={(event) => setFormState((prev) => ({ ...prev, title: event.target.value }))}
              aria-invalid={Boolean(errors.title)}
            />
            {errors.title && <p className="text-xs text-[hsl(var(--danger))] mt-1">{errors.title}</p>}
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Slug (optional)</label>
            <Input
              value={formState.slug}
              onChange={(event) => setFormState((prev) => ({ ...prev, slug: event.target.value }))}
              aria-invalid={Boolean(errors.slug)}
            />
            {errors.slug && <p className="text-xs text-[hsl(var(--danger))] mt-1">{errors.slug}</p>}
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Source Type *</label>
            <Select
              value={formState.source_type}
              onValueChange={(value) => setFormState((prev) => ({ ...prev, source_type: value as VideoSourceType }))}
            >
              <SelectTrigger className="h-11 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                <SelectValue placeholder="Select source type" />
              </SelectTrigger>
              <SelectContent>
                {sourceTypeOptions.map((type) => (
                  <SelectItem key={type} value={type}>
                    {type.replace(/_/g, " ")}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Source URL *</label>
            <Input
              value={formState.source_url}
              onChange={(event) => setFormState((prev) => ({ ...prev, source_url: event.target.value }))}
              placeholder="https://youtube.com/watch?v=..."
              aria-invalid={Boolean(errors.source_url)}
            />
            {errors.source_url && <p className="text-xs text-[hsl(var(--danger))] mt-1">{errors.source_url}</p>}
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Status</label>
            <Select
              value={formState.status}
              onValueChange={(value) => setFormState((prev) => ({ ...prev, status: value as VideoStatus }))}
            >
              <SelectTrigger className="h-11 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                <SelectValue placeholder="Select status" />
              </SelectTrigger>
              <SelectContent>
                {statusOptions.map((status) => (
                  <SelectItem key={status} value={status}>
                    {status}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Category</label>
            <Select
              value={formState.category_id || "none"}
              onValueChange={(value) => setFormState((prev) => ({ ...prev, category_id: value === "none" ? "" : value }))}
            >
              <SelectTrigger className="h-11 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                <SelectValue placeholder="Select category" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="none">No category</SelectItem>
                {categories.map((category) => (
                  <SelectItem key={category.id} value={category.id}>
                    {category.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Embed URL</label>
            <Input
              value={formState.embed_url}
              onChange={(event) => setFormState((prev) => ({ ...prev, embed_url: event.target.value }))}
              placeholder="Auto-derived from source URL"
            />
            <p className="text-xs text-[hsl(var(--text-tertiary))] mt-1">
              Leave blank to auto-derive from source URL
            </p>
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Thumbnail URL</label>
            <Input
              value={formState.thumbnail_url}
              onChange={(event) => setFormState((prev) => ({ ...prev, thumbnail_url: event.target.value }))}
              placeholder="Auto-derived for YouTube"
            />
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Duration (seconds)</label>
            <Input
              type="number"
              min={0}
              value={formState.duration_seconds ?? ""}
              onChange={(event) => {
                const val = event.target.value ? parseInt(event.target.value, 10) : null;
                setFormState((prev) => ({ ...prev, duration_seconds: val }));
              }}
            />
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Tags</label>
            <Input
              placeholder="Comma-separated tags"
              value={tagsText}
              onChange={(event) => setTagsText(event.target.value)}
            />
          </div>
        </div>

        <div>
          <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Description</label>
          <Textarea
            value={formState.description}
            onChange={(event) => setFormState((prev) => ({ ...prev, description: event.target.value }))}
            className="min-h-[100px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px]"
          />
        </div>

        <div>
          <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Transcript</label>
          <Textarea
            value={formState.transcript_text}
            onChange={(event) => setFormState((prev) => ({ ...prev, transcript_text: event.target.value }))}
            className="min-h-[200px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px] font-mono text-sm"
            placeholder="Full transcript for accessibility and search..."
          />
        </div>

        <div className="grid gap-6 md:grid-cols-2">
          <div className="space-y-2">
            <label className="block text-label text-[hsl(var(--text-secondary))]">Health Issues</label>
            <MultiSelect
              options={healthIssues.map((hi) => ({ id: hi.id, label: hi.name }))}
              selected={formState.health_issue_ids}
              onChange={(values) => setFormState((prev) => ({ ...prev, health_issue_ids: values }))}
              emptyLabel="No health issues available"
            />
            {errors.health_issue_ids && <p className="text-xs text-[hsl(var(--danger))]">{errors.health_issue_ids}</p>}
          </div>
          <div className="space-y-2">
            <label className="block text-label text-[hsl(var(--text-secondary))]">Symptoms</label>
            <MultiSelect
              options={symptoms.map((s) => ({ id: s.id, label: s.name }))}
              selected={formState.symptom_ids}
              onChange={(values) => setFormState((prev) => ({ ...prev, symptom_ids: values }))}
              emptyLabel="No symptoms available"
            />
          </div>
        </div>

        <div className="space-y-4">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h4 className="text-[18px] font-semibold text-[hsl(var(--text-primary))]">Sources / Citations</h4>
              <p className="text-xs text-[hsl(var(--text-tertiary))]">Add references for your video content.</p>
            </div>
            <Button variant="outline" onClick={addSource}>
              + Add Source
            </Button>
          </div>

          {formState.sources.length === 0 ? (
            <p className="text-sm text-[hsl(var(--text-tertiary))]">No sources added yet.</p>
          ) : (
            <div className="space-y-3">
              {formState.sources.map((source, index) => (
                <div
                  key={index}
                  className="grid gap-3 rounded-[16px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] p-4 md:grid-cols-5"
                >
                  <div>
                    <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Title</label>
                    <Input
                      value={source.title}
                      onChange={(event) => updateSource(index, { title: event.target.value })}
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Publisher</label>
                    <Input
                      value={source.publisher ?? ""}
                      onChange={(event) => updateSource(index, { publisher: event.target.value })}
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">URL</label>
                    <Input
                      value={source.url ?? ""}
                      onChange={(event) => updateSource(index, { url: event.target.value })}
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Date</label>
                    <Input
                      value={source.date ?? ""}
                      onChange={(event) => updateSource(index, { date: event.target.value })}
                    />
                  </div>
                  <div className="flex items-end justify-end">
                    <Button variant="outline" onClick={() => removeSource(index)}>
                      Remove
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div>
          <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Medical Disclaimer</label>
          <Textarea
            value={formState.medical_disclaimer}
            onChange={(event) => setFormState((prev) => ({ ...prev, medical_disclaimer: event.target.value }))}
            className="min-h-[100px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px]"
          />
        </div>

        {/* Video Preview */}
        {formState.embed_url && (
          <div className="space-y-2">
            <h4 className="text-[18px] font-semibold text-[hsl(var(--text-primary))]">Preview</h4>
            <div className="aspect-video max-w-2xl rounded-[12px] overflow-hidden bg-[hsl(var(--surface-700))]">
              <iframe
                src={formState.embed_url}
                title="Video preview"
                className="w-full h-full"
                allowFullScreen
              />
            </div>
          </div>
        )}

        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="text-xs text-[hsl(var(--text-tertiary))]">
            {isEditing ? "Metadata is updated automatically when you save." : "Metadata will be set on first save."}
          </div>
          <div className="flex items-center gap-2">
            <Button variant="outline" onClick={resetForm}>
              Clear
            </Button>
            <Button onClick={handleSave} disabled={isSaving || isLoading}>
              {isSaving ? "Saving..." : "Save"}
            </Button>
          </div>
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
            <AlertDialogTitle>Delete video</AlertDialogTitle>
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

export default VideosPage;
