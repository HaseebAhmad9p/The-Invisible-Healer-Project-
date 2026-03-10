import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import AdminShell from "@/layouts/AdminShell";
import MultiSelect from "../components/MultiSelect";
import { adminApi } from "../api/adminApi";
import { getErrorMessage } from "../utils/errorMessage";
import { getValidationMessage } from "../utils/validationMessage";
import type {
  BlogPost,
  BlogPostPayload,
  BlogPostStatus,
  BlogPostVisibility,
  BlogSource,
  Category,
  Food,
  HealthIssue,
  Product,
  Remedy,
  Symptom,
} from "../types";
import { Badge } from "@/shared/components/ui/badge";
import { Button } from "@/shared/components/ui/button";
import { Input } from "@/shared/components/ui/input";
import { Textarea } from "@/shared/components/ui/textarea";
import { toast } from "@/shared/components/ui/sonner";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/shared/components/ui/accordion";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/shared/components/ui/select";
import { Image, Info, PencilLine, Save } from "lucide-react";

const statusOptions: BlogPostStatus[] = ["draft", "published", "archived"];
const visibilityOptions: { value: BlogPostVisibility; label: string }[] = [
  { value: "public", label: "Public" },
  { value: "unlisted", label: "Private" },
];

const DEFAULT_DISCLAIMER =
  "This content is for educational purposes only and is not a substitute for professional medical advice, diagnosis, or treatment. Always seek the advice of your physician or other qualified health provider with any questions you may have regarding a medical condition.";

const createEmptySource = (): BlogSource => ({
  title: "",
  publisher: "",
  url: "",
  date: "",
});

type FormErrors = Partial<Record<keyof BlogPostPayload, string>>;

type BlogPostFormState = {
  id: string;
  title: string;
  slug: string;
  excerpt: string;
  content_md: string;
  cover_image_url: string;
  status: BlogPostStatus;
  visibility: BlogPostVisibility;
  category_id: string;
  health_issue_ids: string[];
  symptom_ids: string[];
  food_ids: string[];
  product_ids: string[];
  remedy_ids: string[];
  tags: string[];
  reading_time_minutes: number | null;
  seo_title: string;
  seo_description: string;
  sources: BlogSource[];
  medical_disclaimer: string;
  author_user_id: string;
};

const createEmptyForm = (): BlogPostFormState => ({
  id: "",
  title: "",
  slug: "",
  excerpt: "",
  content_md: "",
  cover_image_url: "",
  status: "draft",
  visibility: "public",
  category_id: "",
  health_issue_ids: [],
  symptom_ids: [],
  food_ids: [],
  product_ids: [],
  remedy_ids: [],
  tags: [],
  reading_time_minutes: null,
  seo_title: "",
  seo_description: "",
  sources: [],
  medical_disclaimer: DEFAULT_DISCLAIMER,
  author_user_id: "",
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

const parseTags = (value: string) =>
  value
    .split(/[,\n]+/)
    .map((tag) => tag.trim())
    .filter(Boolean);

const BlogPostMetadataPage = () => {
  const navigate = useNavigate();
  const { id } = useParams();
  const [postId, setPostId] = useState<string | null>(id ?? null);
  const [formState, setFormState] = useState<BlogPostFormState>(createEmptyForm());
  const [categories, setCategories] = useState<Category[]>([]);
  const [healthIssues, setHealthIssues] = useState<HealthIssue[]>([]);
  const [symptoms, setSymptoms] = useState<Symptom[]>([]);
  const [foods, setFoods] = useState<Food[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [remedies, setRemedies] = useState<Remedy[]>([]);
  const [tagsText, setTagsText] = useState("");
  const [errors, setErrors] = useState<FormErrors>({});
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);
  const [slugTouched, setSlugTouched] = useState(false);

  useEffect(() => {
    setPostId(id ?? null);
  }, [id]);

  useEffect(() => {
    if (slugTouched) return;
    if (!formState.title.trim()) return;
    const generated = generateSlug(formState.title);
    setFormState((prev) => ({ ...prev, slug: generated }));
  }, [formState.title, slugTouched]);

  const contentText = formState.content_md.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();
  const hasContent = contentText.length > 0;
  const wordCount = hasContent ? contentText.split(" ").length : 0;

  const loadData = async () => {
    setIsLoading(true);
    try {
      const [
        categoriesData,
        healthIssuesData,
        symptomsData,
        foodsData,
        productsData,
        remediesData,
        blogPostData,
      ] = await Promise.all([
        adminApi.listCategories(),
        adminApi.listHealthIssues(),
        adminApi.listSymptoms(),
        adminApi.listFoods(),
        adminApi.listProducts(),
        adminApi.listRemedies(),
        postId ? adminApi.getBlogPost(postId) : Promise.resolve(null),
      ]);

      setCategories(categoriesData);
      setHealthIssues(healthIssuesData);
      setSymptoms(symptomsData);
      setFoods(foodsData);
      setProducts(productsData);
      setRemedies(remediesData);

      if (blogPostData) {
        setFormState({
          id: blogPostData.id,
          title: blogPostData.title,
          slug: blogPostData.slug,
          excerpt: blogPostData.excerpt ?? "",
          content_md: blogPostData.content_md,
          cover_image_url: blogPostData.cover_image_url ?? "",
          status: blogPostData.status,
          visibility: blogPostData.visibility,
          category_id: blogPostData.category_id ?? "",
          health_issue_ids: blogPostData.health_issue_ids,
          symptom_ids: blogPostData.symptom_ids,
          food_ids: blogPostData.food_ids,
          product_ids: blogPostData.product_ids,
          remedy_ids: blogPostData.remedy_ids,
          tags: blogPostData.tags,
          reading_time_minutes: blogPostData.reading_time_minutes ?? null,
          seo_title: blogPostData.seo_title ?? "",
          seo_description: blogPostData.seo_description ?? "",
          sources: blogPostData.sources ?? [],
          medical_disclaimer: blogPostData.medical_disclaimer ?? DEFAULT_DISCLAIMER,
          author_user_id: blogPostData.author_user_id ?? "",
        });
        setTagsText(blogPostData.tags.join(", "));
        setLastUpdated(blogPostData.metadata?.last_updated ?? null);
        setSlugTouched(true);
        setErrors({});
      } else {
        setFormState(createEmptyForm());
        setTagsText("");
        setLastUpdated(null);
        setSlugTouched(false);
        setErrors({});
      }
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to load metadata"));
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [postId]);

  const healthIssueOptions = useMemo(
    () => healthIssues.map((issue) => ({ id: issue.id, label: issue.name, description: issue.overview })),
    [healthIssues],
  );

  const symptomOptions = useMemo(
    () => symptoms.map((symptom) => ({ id: symptom.id, label: symptom.name, description: symptom.overview })),
    [symptoms],
  );

  const foodOptions = useMemo(
    () => foods.map((food) => ({ id: food.id, label: food.name, description: food.description })),
    [foods],
  );

  const productOptions = useMemo(
    () => products.map((product) => ({ id: product.id, label: product.name, description: product.description })),
    [products],
  );

  const remedyOptions = useMemo(
    () => remedies.map((remedy) => ({ id: remedy.id, label: remedy.name, description: remedy.description })),
    [remedies],
  );

  const validateForm = () => {
    const nextErrors: FormErrors = {};

    if (!formState.title.trim()) {
      nextErrors.title = "Title is required";
    }
    if (!formState.slug.trim()) {
      nextErrors.slug = "Slug is required";
    }
    if (!formState.status) {
      nextErrors.status = "Status is required";
    }
    if (!formState.visibility) {
      nextErrors.visibility = "Visibility is required";
    }
    if (!formState.category_id) {
      nextErrors.category_id = "Category is required";
    }
    if (!formState.cover_image_url.trim()) {
      nextErrors.cover_image_url = "Cover image URL is required";
    }

    return nextErrors;
  };

  const buildPayload = (): BlogPostPayload => {
    return {
      title: formState.title.trim(),
      slug: formState.slug.trim(),
      excerpt: formState.excerpt.trim() || undefined,
      content_md: formState.content_md,
      cover_image_url: formState.cover_image_url.trim() || undefined,
      status: formState.status,
      visibility: formState.visibility,
      category_id: formState.category_id || undefined,
      health_issue_ids: formState.health_issue_ids,
      symptom_ids: formState.symptom_ids,
      food_ids: formState.food_ids,
      product_ids: formState.product_ids,
      remedy_ids: formState.remedy_ids,
      tags: parseTags(tagsText),
      reading_time_minutes: formState.reading_time_minutes ?? undefined,
      seo_title: formState.seo_title.trim() || undefined,
      seo_description: formState.seo_description.trim() || undefined,
      sources: formState.sources,
      medical_disclaimer: formState.medical_disclaimer.trim() || undefined,
      author_user_id: formState.author_user_id || undefined,
    };
  };

  const saveMetadata = async (): Promise<BlogPost | null> => {
    const validationErrors = validateForm();
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) {
      toast(getValidationMessage(validationErrors));
      return null;
    }

    setIsSaving(true);
    try {
      const payload = buildPayload();
      if (postId) {
        const updated = await adminApi.updateBlogPost(postId, payload);
        setFormState((prev) => ({
          ...prev,
          id: updated.id,
          tags: payload.tags ?? [],
        }));
        setLastUpdated(updated.metadata?.last_updated ?? null);
        toast("Metadata saved");
        return updated;
      }

      const created = await adminApi.createBlogPost(payload);
      setPostId(created.id);
      setFormState((prev) => ({
        ...prev,
        id: created.id,
        tags: payload.tags ?? [],
      }));
      setLastUpdated(created.metadata?.last_updated ?? null);
      navigate(`/blog-posts/${created.id}`, { replace: true });
      toast("Metadata saved");
      return created;
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to save metadata"));
      return null;
    } finally {
      setIsSaving(false);
    }
  };

  const handleWriteContent = async () => {
    const saved = await saveMetadata();
    if (!saved) return;
    navigate(`/blog-posts/${saved.id}/editor`);
  };

  const addSource = () => {
    setFormState((prev) => ({ ...prev, sources: [...prev.sources, createEmptySource()] }));
  };

  const updateSource = (index: number, patch: Partial<BlogSource>) => {
    setFormState((prev) => ({
      ...prev,
      sources: prev.sources.map((source, idx) => (idx === index ? { ...source, ...patch } : source)),
    }));
  };

  const removeSource = (index: number) => {
    setFormState((prev) => ({
      ...prev,
      sources: prev.sources.filter((_, idx) => idx !== index),
    }));
  };

  if (isLoading) {
    return (
      <AdminShell
        title="Notebook details"
        description="Set the essential metadata before writing content."
        actions={
          <div className="flex items-center gap-2">
            <Button variant="outline" asChild>
              <Link to="/blog-posts">Back to notebooks</Link>
            </Button>
          </div>
        }
      >
        <div className="flex items-center justify-center min-h-[50vh] text-muted-foreground">
          Loading metadata...
        </div>
      </AdminShell>
    );
  }

  return (
    <AdminShell
      title="Notebook details"
      description="Set the essential metadata before writing content."
      actions={
        <div className="flex items-center gap-2">
          <Button variant="outline" asChild>
            <Link to="/blog-posts">Back to notebooks</Link>
          </Button>
          <Button onClick={saveMetadata} disabled={isSaving || isLoading}>
            <Save className="mr-2 h-4 w-4" />
            {isSaving ? "Saving..." : "Save metadata"}
          </Button>
        </div>
      }
    >
      <div className="space-y-6">
        <div className="card-premium p-6 space-y-6">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h2 className="text-lg font-semibold text-foreground">Core metadata</h2>
              <p className="text-sm text-muted-foreground">
                These fields define how the notebook appears in the library.
              </p>
            </div>
            <Badge variant="outline" className="text-xs">
              {postId ? "Editing" : "New"}
            </Badge>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <label className="block text-sm text-muted-foreground mb-2">Title *</label>
              <Input
                value={formState.title}
                onChange={(event) =>
                  setFormState((prev) => ({ ...prev, title: event.target.value }))
                }
                aria-invalid={Boolean(errors.title)}
              />
              {errors.title && <p className="text-xs text-destructive mt-1">{errors.title}</p>}
            </div>
            <div>
              <label className="block text-sm text-muted-foreground mb-2">Slug *</label>
              <Input
                value={formState.slug}
                onChange={(event) => {
                  setSlugTouched(true);
                  setFormState((prev) => ({ ...prev, slug: event.target.value }));
                }}
                aria-invalid={Boolean(errors.slug)}
              />
              {errors.slug && <p className="text-xs text-destructive mt-1">{errors.slug}</p>}
            </div>
            <div>
              <label className="block text-sm text-muted-foreground mb-2">Status *</label>
              <Select
                value={formState.status}
                onValueChange={(value) =>
                  setFormState((prev) => ({ ...prev, status: value as BlogPostStatus }))
                }
              >
                <SelectTrigger className="h-10" aria-invalid={Boolean(errors.status)}>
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
              {errors.status && <p className="text-xs text-destructive mt-1">{errors.status}</p>}
            </div>
            <div>
              <label className="block text-sm text-muted-foreground mb-2">Visibility *</label>
              <Select
                value={formState.visibility}
                onValueChange={(value) =>
                  setFormState((prev) => ({ ...prev, visibility: value as BlogPostVisibility }))
                }
              >
                <SelectTrigger className="h-10" aria-invalid={Boolean(errors.visibility)}>
                  <SelectValue placeholder="Select visibility" />
                </SelectTrigger>
                <SelectContent>
                  {visibilityOptions.map((option) => (
                    <SelectItem key={option.value} value={option.value}>
                      {option.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <p className="mt-2 text-xs text-muted-foreground">
                Private notebooks are unlisted and only visible with a direct link.
              </p>
              {errors.visibility && (
                <p className="text-xs text-destructive mt-1">{errors.visibility}</p>
              )}
            </div>
            <div>
              <label className="block text-sm text-muted-foreground mb-2">Category *</label>
              <Select
                value={formState.category_id}
                onValueChange={(value) =>
                  setFormState((prev) => ({ ...prev, category_id: value }))
                }
              >
                <SelectTrigger className="h-10" aria-invalid={Boolean(errors.category_id)}>
                  <SelectValue placeholder="Select category" />
                </SelectTrigger>
                <SelectContent>
                  {categories.map((category) => (
                    <SelectItem key={category.id} value={category.id}>
                      {category.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              {errors.category_id && (
                <p className="text-xs text-destructive mt-1">{errors.category_id}</p>
              )}
            </div>
            <div>
              <label className="block text-sm text-muted-foreground mb-2">Cover image URL *</label>
              <Input
                type="url"
                value={formState.cover_image_url}
                onChange={(event) =>
                  setFormState((prev) => ({ ...prev, cover_image_url: event.target.value }))
                }
                aria-invalid={Boolean(errors.cover_image_url)}
              />
              {errors.cover_image_url && (
                <p className="text-xs text-destructive mt-1">{errors.cover_image_url}</p>
              )}
            </div>
          </div>

          <div className="rounded-lg border border-border bg-secondary/20 p-3">
            <div className="flex items-center gap-2 text-xs text-muted-foreground mb-3">
              <Image className="h-4 w-4" />
              Cover preview
            </div>
            <div className="relative h-40 w-full overflow-hidden rounded-md bg-muted/40">
              {formState.cover_image_url ? (
                <img
                  src={formState.cover_image_url}
                  alt="Cover preview"
                  className="h-full w-full object-cover"
                  loading="lazy"
                />
              ) : (
                <div className="flex h-full w-full items-center justify-center text-muted-foreground text-sm">
                  Add a cover image URL to preview it here.
                </div>
              )}
            </div>
          </div>

          <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
            <div className="flex items-center gap-3 rounded-lg border border-border bg-secondary/30 p-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-secondary">
                <Info className="h-5 w-5 text-muted-foreground" />
              </div>
              <div>
                <p className="text-sm font-medium text-foreground">
                  {hasContent ? "Content added" : "No content yet"}
                </p>
                <p className="text-xs text-muted-foreground">
                  {hasContent
                    ? `${wordCount} words · Last updated ${formatUpdatedDate(lastUpdated ?? undefined)}`
                    : "Write content to complete this notebook."}
                </p>
              </div>
            </div>
            <Button onClick={handleWriteContent} disabled={isSaving || isLoading}>
              <PencilLine className="mr-2 h-4 w-4" />
              Write content
            </Button>
          </div>
        </div>

        <div className="card-premium p-6">
          <Accordion type="single" collapsible defaultValue="">
            <AccordionItem value="advanced" className="border-none">
              <AccordionTrigger className="text-base">Advanced</AccordionTrigger>
              <AccordionContent>
                <div className="space-y-6">
                  <div className="grid gap-4 md:grid-cols-2">
                    <div className="md:col-span-2">
                      <label className="block text-sm text-muted-foreground mb-2">Excerpt</label>
                      <Textarea
                        value={formState.excerpt}
                        onChange={(event) =>
                          setFormState((prev) => ({ ...prev, excerpt: event.target.value }))
                        }
                        rows={3}
                      />
                    </div>
                    <div>
                      <label className="block text-sm text-muted-foreground mb-2">Tags</label>
                      <Input
                        value={tagsText}
                        onChange={(event) => setTagsText(event.target.value)}
                        placeholder="e.g., gut health, stress"
                      />
                    </div>
                    <div>
                      <label className="block text-sm text-muted-foreground mb-2">Reading time (minutes)</label>
                      <Input
                        type="number"
                        min={0}
                        value={formState.reading_time_minutes ?? ""}
                        onChange={(event) =>
                          setFormState((prev) => ({
                            ...prev,
                            reading_time_minutes: event.target.value
                              ? Number(event.target.value)
                              : null,
                          }))
                        }
                      />
                    </div>
                  </div>

                  <div className="grid gap-4 md:grid-cols-2">
                    <div>
                      <label className="block text-sm text-muted-foreground mb-2">SEO title</label>
                      <Input
                        value={formState.seo_title}
                        onChange={(event) =>
                          setFormState((prev) => ({ ...prev, seo_title: event.target.value }))
                        }
                      />
                    </div>
                    <div>
                      <label className="block text-sm text-muted-foreground mb-2">SEO description</label>
                      <Textarea
                        value={formState.seo_description}
                        onChange={(event) =>
                          setFormState((prev) => ({ ...prev, seo_description: event.target.value }))
                        }
                        rows={2}
                      />
                    </div>
                  </div>

                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="text-sm font-medium text-foreground">Sources & citations</p>
                        <p className="text-xs text-muted-foreground">Add references that support this notebook.</p>
                      </div>
                      <Button type="button" variant="outline" onClick={addSource}>
                        Add source
                      </Button>
                    </div>
                    {formState.sources.length === 0 ? (
                      <p className="text-sm text-muted-foreground">No sources added yet.</p>
                    ) : (
                      <div className="space-y-3">
                        {formState.sources.map((source, index) => (
                          <div key={`source-${index}`} className="rounded-lg border border-border p-4">
                            <div className="grid gap-3 md:grid-cols-2">
                              <div>
                                <label className="block text-xs text-muted-foreground mb-1">Title</label>
                                <Input
                                  value={source.title}
                                  onChange={(event) => updateSource(index, { title: event.target.value })}
                                />
                              </div>
                              <div>
                                <label className="block text-xs text-muted-foreground mb-1">Publisher</label>
                                <Input
                                  value={source.publisher}
                                  onChange={(event) => updateSource(index, { publisher: event.target.value })}
                                />
                              </div>
                              <div>
                                <label className="block text-xs text-muted-foreground mb-1">URL</label>
                                <Input
                                  value={source.url}
                                  onChange={(event) => updateSource(index, { url: event.target.value })}
                                />
                              </div>
                              <div>
                                <label className="block text-xs text-muted-foreground mb-1">Date</label>
                                <Input
                                  value={source.date}
                                  onChange={(event) => updateSource(index, { date: event.target.value })}
                                />
                              </div>
                            </div>
                            <div className="mt-3 flex justify-end">
                              <Button type="button" variant="ghost" onClick={() => removeSource(index)}>
                                Remove
                              </Button>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  <div>
                    <label className="block text-sm text-muted-foreground mb-2">Medical disclaimer</label>
                    <Textarea
                      value={formState.medical_disclaimer}
                      onChange={(event) =>
                        setFormState((prev) => ({ ...prev, medical_disclaimer: event.target.value }))
                      }
                      rows={4}
                    />
                  </div>

                  <div className="grid gap-4 md:grid-cols-2">
                    <div>
                      <label className="block text-sm text-muted-foreground mb-2">Health issues</label>
                      <MultiSelect
                        options={healthIssueOptions}
                        selected={formState.health_issue_ids}
                        onChange={(next) => setFormState((prev) => ({ ...prev, health_issue_ids: next }))}
                      />
                    </div>
                    <div>
                      <label className="block text-sm text-muted-foreground mb-2">Symptoms</label>
                      <MultiSelect
                        options={symptomOptions}
                        selected={formState.symptom_ids}
                        onChange={(next) => setFormState((prev) => ({ ...prev, symptom_ids: next }))}
                      />
                    </div>
                    <div>
                      <label className="block text-sm text-muted-foreground mb-2">Foods</label>
                      <MultiSelect
                        options={foodOptions}
                        selected={formState.food_ids}
                        onChange={(next) => setFormState((prev) => ({ ...prev, food_ids: next }))}
                      />
                    </div>
                    <div>
                      <label className="block text-sm text-muted-foreground mb-2">Products</label>
                      <MultiSelect
                        options={productOptions}
                        selected={formState.product_ids}
                        onChange={(next) => setFormState((prev) => ({ ...prev, product_ids: next }))}
                      />
                    </div>
                    <div>
                      <label className="block text-sm text-muted-foreground mb-2">Remedies</label>
                      <MultiSelect
                        options={remedyOptions}
                        selected={formState.remedy_ids}
                        onChange={(next) => setFormState((prev) => ({ ...prev, remedy_ids: next }))}
                      />
                    </div>
                  </div>
                </div>
              </AccordionContent>
            </AccordionItem>
          </Accordion>
        </div>

        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="text-xs text-muted-foreground">
            {postId ? "Metadata updates are saved immediately." : "Save to create a new notebook."}
          </div>
          <div className="flex items-center gap-2">
            <Button variant="outline" asChild>
              <Link to="/blog-posts">Cancel</Link>
            </Button>
            <Button onClick={saveMetadata} disabled={isSaving || isLoading}>
              <Save className="mr-2 h-4 w-4" />
              {isSaving ? "Saving..." : "Save metadata"}
            </Button>
          </div>
        </div>
      </div>
    </AdminShell>
  );
};

export default BlogPostMetadataPage;
