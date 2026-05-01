import { useEffect, useMemo, useState, useRef } from "react";
import { Link, useNavigate } from "react-router-dom";
import AdminShell from "@/layouts/AdminShell";
import { adminApi } from "../api/adminApi";
import { generateFoodId } from "../utils/idGenerator";
import { getErrorMessage } from "../utils/errorMessage";
import { getValidationMessage } from "../utils/validationMessage";
import type {
  Food,
  FoodCategory,
  FoodPayload,
  FoodSymptomLinkInput,
  HealthIssueStatus,
  NutritionalContext,
  Symptom,
} from "../types";
import ContentEditorCallout from "../components/ContentEditorCallout";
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
import { Checkbox } from "@/shared/components/ui/checkbox";
import { Label } from "@/shared/components/ui/label";

const statusOptions: HealthIssueStatus[] = ["draft", "published", "deprecated"];

// Nutritional context properties with labels
const nutritionalProperties: { key: keyof NutritionalContext; label: string; group: string }[] = [
  { key: "high_sugar", label: "High Sugar", group: "Sugar" },
  { key: "low_sugar", label: "Low Sugar", group: "Sugar" },
  { key: "inflammatory", label: "Inflammatory", group: "Inflammation" },
  { key: "anti_inflammatory", label: "Anti-inflammatory", group: "Inflammation" },
  { key: "cooling", label: "Cooling", group: "Temperature" },
  { key: "heating", label: "Heating", group: "Temperature" },
  { key: "high_fiber", label: "High Fiber", group: "Nutrients" },
  { key: "high_protein", label: "High Protein", group: "Nutrients" },
  { key: "low_carb", label: "Low Carb", group: "Nutrients" },
  { key: "antioxidant_rich", label: "Antioxidant Rich", group: "Properties" },
  { key: "probiotic", label: "Probiotic", group: "Properties" },
  { key: "prebiotic", label: "Prebiotic", group: "Properties" },
  { key: "hydrating", label: "Hydrating", group: "Properties" },
  { key: "diuretic", label: "Diuretic", group: "Properties" },
  { key: "acidic", label: "Acidic", group: "pH" },
  { key: "alkaline", label: "Alkaline", group: "pH" },
];

const parseList = (value: string) =>
  value
    .split(/[\n,]+/)
    .map((item) => item.trim())
    .filter(Boolean);

type FormErrors = Partial<Record<keyof FoodPayload, string>>;

type FoodFormState = {
  id: string;
  name: string;
  category_id: string;
  overview: string;
  preparation_tips: string;
  serving_suggestions: string;
  image_url: string;
  status: HealthIssueStatus;
};

const createEmptyForm = (): FoodFormState => ({
  id: "",
  name: "",
  category_id: "",
  overview: "",
  preparation_tips: "",
  serving_suggestions: "",
  image_url: "",
  status: "draft",
});

const createEmptyNutritionalContext = (): NutritionalContext => ({});

const FoodsPage = () => {
  const [foods, setFoods] = useState<Food[]>([]);
  const [foodCategories, setFoodCategories] = useState<FoodCategory[]>([]);
  const [symptoms, setSymptoms] = useState<Symptom[]>([]);
  const [categoryFilter, setCategoryFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");
  const [formState, setFormState] = useState<FoodFormState>(createEmptyForm());
  const [benefitsText, setBenefitsText] = useState("");
  const [risksText, setRisksText] = useState("");
  const [tagsText, setTagsText] = useState("");
  const [aliasesText, setAliasesText] = useState("");
  const [nutritionalContext, setNutritionalContext] = useState<NutritionalContext>(createEmptyNutritionalContext());
  const [linkedSymptoms, setLinkedSymptoms] = useState<FoodSymptomLinkInput[]>([]);
  const [errors, setErrors] = useState<FormErrors>({});
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Food | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const navigate = useNavigate();
  const [isUploading, setIsUploading] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const isEditing = Boolean(selectedId);
  const existingIds = useMemo(() => foods.map((food) => food.id), [foods]);
  const selectedFood = useMemo(
    () => foods.find((food) => food.id === selectedId) ?? null,
    [foods, selectedId],
  );
  const categoryMap = useMemo(
    () => new Map(foodCategories.map((cat) => [cat.id, cat.name])),
    [foodCategories]
  );
  const symptomMap = useMemo(
    () => new Map(symptoms.map((sym) => [sym.id, sym.name])),
    [symptoms]
  );

  const filteredFoods = useMemo(() => {
    let results = foods;
    if (categoryFilter) {
      results = results.filter((food) => food.category_id === categoryFilter);
    }
    if (statusFilter) {
      results = results.filter((food) => food.status === statusFilter);
    }
    if (!searchTerm.trim()) return results;
    const query = searchTerm.trim().toLowerCase();
    return results.filter(
      (food) =>
        food.id.toLowerCase().includes(query) ||
        food.name.toLowerCase().includes(query) ||
        food.tags.some((tag) => tag.toLowerCase().includes(query))
    );
  }, [foods, searchTerm, categoryFilter, statusFilter]);

  useEffect(() => {
    if (isEditing) return;
    const generated = generateFoodId(formState.name, existingIds);
    if (generated !== formState.id) {
      setFormState((prev) => ({ ...prev, id: generated }));
    }
  }, [formState.name, existingIds, isEditing, formState.id]);

  const loadData = async () => {
    setIsLoading(true);
    try {
      const [foodData, categoryData, symptomData] = await Promise.all([
        adminApi.listFoods(),
        adminApi.listFoodCategories(),
        adminApi.listSymptoms(),
      ]);
      setFoods(foodData);
      setFoodCategories(categoryData);
      setSymptoms(symptomData);
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to load foods"));
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const resetForm = () => {
    setFormState(createEmptyForm());
    setBenefitsText("");
    setRisksText("");
    setTagsText("");
    setAliasesText("");
    setNutritionalContext(createEmptyNutritionalContext());
    setLinkedSymptoms([]);
    setErrors({});
    setSelectedId(null);
  };

  const handleEdit = (food: Food) => {
    setSelectedId(food.id);
    setFormState({
      id: food.id,
      name: food.name,
      category_id: food.category_id ?? "",
      overview: food.overview,
      preparation_tips: food.preparation_tips ?? "",
      serving_suggestions: food.serving_suggestions ?? "",
      image_url: food.image_url ?? "",
      status: food.status,
    });
    setBenefitsText(food.benefits.join("\n"));
    setRisksText(food.risks.join("\n"));
    setTagsText(food.tags.join(", "));
    setAliasesText(food.aliases.join(", "));
    setNutritionalContext(food.nutritional_context ?? {});
    setLinkedSymptoms(
      food.linked_symptoms?.map((link) => ({
        symptom_id: link.symptom_id,
        relationship_type: link.relationship_type,
        priority: link.priority,
        reason: link.reason,
      })) ?? []
    );
    setErrors({});
  };

  const validateForm = (payload: FoodPayload): FormErrors => {
    const nextErrors: FormErrors = {};
    if (!payload.name.trim()) {
      nextErrors.name = "Name is required";
    }
    if (!payload.overview.trim()) {
      nextErrors.overview = "Overview is required";
    }
    return nextErrors;
  };

  const handleImageUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setIsUploading(true);
    try {
      const result = await adminApi.uploadFoodImage(file, formState.id || undefined);
      setFormState((prev) => ({ ...prev, image_url: result.url }));
      toast("Image uploaded successfully");
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to upload image"));
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }
  };

  const handleSave = async () => {
    const payload: FoodPayload = {
      id: formState.id,
      name: formState.name,
      category_id: formState.category_id || undefined,
      overview: formState.overview,
      benefits: parseList(benefitsText),
      risks: parseList(risksText),
      nutritional_context: nutritionalContext,
      preparation_tips: formState.preparation_tips.trim() || undefined,
      serving_suggestions: formState.serving_suggestions.trim() || undefined,
      tags: parseList(tagsText),
      aliases: parseList(aliasesText),
      image_url: formState.image_url.trim() || undefined,
      status: formState.status,
      linked_symptoms: linkedSymptoms,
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
        const updated = await adminApi.updateFood(selectedId, payload);
        setFoods((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
        toast("Saved");
      } else {
        const created = await adminApi.createFood(payload);
        setFoods((prev) => [...prev, created]);
        setSelectedId(created.id);
        setFormState((prev) => ({ ...prev, id: created.id }));
        toast("Saved");
      }
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Validation error"));
    } finally {
      setIsSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      const result = await adminApi.deleteFood(deleteTarget.id);
      setFoods((prev) => prev.filter((item) => item.id !== deleteTarget.id));
      if (selectedId === deleteTarget.id) {
        resetForm();
      }
      toast(result?.message ?? "Deleted");
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Validation error"));
    } finally {
      setDeleteTarget(null);
    }
  };

  const handleNutritionalChange = (key: keyof NutritionalContext, checked: boolean) => {
    setNutritionalContext((prev) => ({
      ...prev,
      [key]: checked || undefined,
    }));
  };

  const addSymptomLink = () => {
    setLinkedSymptoms((prev) => [
      ...prev,
      { symptom_id: "", relationship_type: "helps", priority: 5 },
    ]);
  };

  const removeSymptomLink = (index: number) => {
    setLinkedSymptoms((prev) => prev.filter((_, i) => i !== index));
  };

  const updateSymptomLink = (index: number, updates: Partial<FoodSymptomLinkInput>) => {
    setLinkedSymptoms((prev) =>
      prev.map((link, i) => (i === index ? { ...link, ...updates } : link))
    );
  };

  return (
    <AdminShell
      title="Foods"
      description="Manage the food knowledge base with nutritional information and health relationships."
      actions={
        <div className="flex items-center gap-2">
          <Button variant="outline" asChild>
            <Link to="/food-categories">Food Categories</Link>
          </Button>
          <Button variant="outline" asChild>
            <Link to="/">Back</Link>
          </Button>
        </div>
      }
    >
      {/* List Section */}
      <div className="card-premium p-6 space-y-6">
        <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
          <div className="flex flex-1 flex-wrap items-center gap-3">
            <Input
              placeholder="Search by ID, name, or tag"
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
              className="max-w-md"
            />
            <Select
              value={categoryFilter || "all"}
              onValueChange={(value) => setCategoryFilter(value === "all" ? "" : value)}
            >
              <SelectTrigger className="h-11 w-[180px] rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                <SelectValue placeholder="All categories" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All categories</SelectItem>
                {foodCategories.map((cat) => (
                  <SelectItem key={cat.id} value={cat.id}>
                    {cat.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Select
              value={statusFilter || "all"}
              onValueChange={(value) => setStatusFilter(value === "all" ? "" : value)}
            >
              <SelectTrigger className="h-11 w-[140px] rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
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
            <Button variant="outline" onClick={loadData} disabled={isLoading}>
              Refresh
            </Button>
          </div>
          <Button onClick={resetForm}>+ Add Food</Button>
        </div>

        <div className="rounded-[16px] border border-[hsl(var(--stroke-200))] overflow-hidden">
          <Table>
            <TableHeader>
              <TableRow className="bg-[hsl(var(--surface-2))]">
                <TableHead>ID</TableHead>
                <TableHead>Name</TableHead>
                <TableHead>Category</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Tags</TableHead>
                <TableHead>Updated</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredFoods.length === 0 ? (
                <TableRow>
                  <TableCell
                    colSpan={7}
                    className="text-center text-sm text-[hsl(var(--text-tertiary))]"
                  >
                    {isLoading ? "Loading foods..." : "No foods found"}
                  </TableCell>
                </TableRow>
              ) : (
                filteredFoods.map((food) => (
                  <TableRow key={food.id}>
                    <TableCell className="text-sm text-[hsl(var(--text-primary))]">
                      {food.id}
                    </TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-primary))]">
                      {food.name}
                    </TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-secondary))]">
                      {categoryMap.get(food.category_id ?? "") ?? "-"}
                    </TableCell>
                    <TableCell>
                      <span
                        className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${
                          food.status === "published"
                            ? "bg-green-100 text-green-800"
                            : food.status === "deprecated"
                              ? "bg-red-100 text-red-800"
                              : "bg-yellow-100 text-yellow-800"
                        }`}
                      >
                        {food.status}
                      </span>
                    </TableCell>
                    <TableCell className="text-xs text-[hsl(var(--text-secondary))]">
                      {food.tags.slice(0, 3).join(", ")}
                      {food.tags.length > 3 && ` +${food.tags.length - 3}`}
                    </TableCell>
                    <TableCell className="text-xs text-[hsl(var(--text-tertiary))]">
                      {food.metadata?.last_updated
                        ? new Date(food.metadata.last_updated).toLocaleDateString()
                        : "-"}
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="inline-flex gap-2">
                        <Button size="sm" variant="outline" onClick={() => handleEdit(food)}>
                          Edit
                        </Button>
                        <Button
                          size="sm"
                          variant="destructive"
                          onClick={() => setDeleteTarget(food)}
                        >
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

      {/* Form Section */}
      <div className="card-premium p-6 space-y-6">
        <div className="flex flex-col gap-1">
          <p className="text-sm text-[hsl(var(--text-secondary))]">
            {isEditing ? `Editing ${formState.id}` : "Create a new food entry"}
          </p>
          <h3 className="text-[20px] font-semibold text-[hsl(var(--text-primary))]">
            Food Details
          </h3>
        </div>

        {/* Basic Info */}
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">ID</label>
            <Input value={formState.id} readOnly className="opacity-70" />
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">
              Category
            </label>
            <Select
              value={formState.category_id || "none"}
              onValueChange={(value) =>
                setFormState((prev) => ({ ...prev, category_id: value === "none" ? "" : value }))
              }
            >
              <SelectTrigger className="h-11 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                <SelectValue placeholder="Select category" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="none">No category</SelectItem>
                {foodCategories.map((cat) => (
                  <SelectItem key={cat.id} value={cat.id}>
                    {cat.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">
              Name *
            </label>
            <Input
              value={formState.name}
              onChange={(event) => setFormState((prev) => ({ ...prev, name: event.target.value }))}
              aria-invalid={Boolean(errors.name)}
            />
            {errors.name && (
              <p className="text-xs text-[hsl(var(--danger))] mt-1">{errors.name}</p>
            )}
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">
              Status
            </label>
            <Select
              value={formState.status}
              onValueChange={(value) =>
                setFormState((prev) => ({ ...prev, status: value as HealthIssueStatus }))
              }
            >
              <SelectTrigger className="h-11 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                <SelectValue />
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
        </div>

        {/* Overview */}
        <div>
          <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">
            Overview *
          </label>
          <Textarea
            value={formState.overview}
            onChange={(event) =>
              setFormState((prev) => ({ ...prev, overview: event.target.value }))
            }
            placeholder="Detailed description of the food, its properties, and general health information..."
            className="min-h-[140px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px]"
            aria-invalid={Boolean(errors.overview)}
          />
          {errors.overview && (
            <p className="text-xs text-[hsl(var(--danger))] mt-1">{errors.overview}</p>
          )}
        </div>

        {isEditing && selectedFood && (
          <ContentEditorCallout
            label="Detailed food content"
            hasContent={Boolean(selectedFood.content_html || selectedFood.content_text)}
            onWrite={() => navigate(`/content/foods/${selectedFood.id}`)}
          />
        )}

        {/* Benefits & Risks */}
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">
              Benefits
            </label>
            <Textarea
              value={benefitsText}
              onChange={(event) => setBenefitsText(event.target.value)}
              placeholder="Add one benefit per line"
              className="min-h-[120px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px]"
            />
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">
              Risks / Contraindications
            </label>
            <Textarea
              value={risksText}
              onChange={(event) => setRisksText(event.target.value)}
              placeholder="Add one risk per line"
              className="min-h-[120px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px]"
            />
          </div>
        </div>

        {/* Nutritional Context */}
        <div>
          <label className="block text-label mb-3 text-[hsl(var(--text-secondary))]">
            Nutritional Context
          </label>
          <div className="grid gap-4 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4">
            {nutritionalProperties.map((prop) => (
              <div key={String(prop.key)} className="flex items-center space-x-2">
                <Checkbox
                  id={String(prop.key)}
                  checked={nutritionalContext[prop.key] === true}
                  onCheckedChange={(checked) =>
                    handleNutritionalChange(prop.key, checked === true)
                  }
                />
                <Label htmlFor={String(prop.key)} className="text-sm cursor-pointer">
                  {prop.label}
                </Label>
              </div>
            ))}
          </div>
        </div>

        {/* Preparation & Serving */}
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">
              Preparation Tips
            </label>
            <Textarea
              value={formState.preparation_tips}
              onChange={(event) =>
                setFormState((prev) => ({ ...prev, preparation_tips: event.target.value }))
              }
              placeholder="How to prepare this food for best results..."
              className="min-h-[100px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px]"
            />
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">
              Serving Suggestions
            </label>
            <Textarea
              value={formState.serving_suggestions}
              onChange={(event) =>
                setFormState((prev) => ({ ...prev, serving_suggestions: event.target.value }))
              }
              placeholder="Recommended portions, combinations, timing..."
              className="min-h-[100px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px]"
            />
          </div>
        </div>

        {/* Tags & Aliases */}
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">
              Tags
            </label>
            <Input
              value={tagsText}
              onChange={(event) => setTagsText(event.target.value)}
              placeholder="digestive, immune, superfood (comma-separated)"
            />
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">
              Aliases
            </label>
            <Input
              value={aliasesText}
              onChange={(event) => setAliasesText(event.target.value)}
              placeholder="Alternative names (comma-separated)"
            />
          </div>
        </div>

        {/* Image Upload */}
        <div>
          <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">
            Image
          </label>
          <div className="flex items-center gap-4">
            <Input
              value={formState.image_url}
              onChange={(event) =>
                setFormState((prev) => ({ ...prev, image_url: event.target.value }))
              }
              placeholder="Image URL"
              className="flex-1"
            />
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              onChange={handleImageUpload}
              className="hidden"
            />
            <Button
              type="button"
              variant="outline"
              onClick={() => fileInputRef.current?.click()}
              disabled={isUploading}
            >
              {isUploading ? "Uploading..." : "Upload"}
            </Button>
          </div>
          {formState.image_url && (
            <div className="mt-2">
              <img
                src={formState.image_url}
                alt="Food preview"
                className="h-24 w-24 object-cover rounded-lg"
                onError={(e) => {
                  (e.target as HTMLImageElement).style.display = "none";
                }}
              />
            </div>
          )}
        </div>

        {/* Linked Symptoms */}
        <div>
          <div className="flex items-center justify-between mb-3">
            <label className="text-label text-[hsl(var(--text-secondary))]">
              Linked Symptoms
            </label>
            <Button type="button" variant="outline" size="sm" onClick={addSymptomLink}>
              + Add Symptom Link
            </Button>
          </div>
          {linkedSymptoms.length === 0 ? (
            <p className="text-sm text-[hsl(var(--text-tertiary))]">
              No symptom links added. Add links to indicate which symptoms this food helps or
              worsens.
            </p>
          ) : (
            <div className="space-y-3">
              {linkedSymptoms.map((link, index) => (
                <div
                  key={index}
                  className="flex flex-wrap items-center gap-3 p-3 rounded-lg bg-[hsl(var(--surface-2))]"
                >
                  <Select
                    value={link.symptom_id || "none"}
                    onValueChange={(value) =>
                      updateSymptomLink(index, { symptom_id: value === "none" ? "" : value })
                    }
                  >
                    <SelectTrigger className="h-9 w-[200px]">
                      <SelectValue placeholder="Select symptom" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="none">Select symptom</SelectItem>
                      {symptoms.map((sym) => (
                        <SelectItem key={sym.id} value={sym.id}>
                          {sym.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <Select
                    value={link.relationship_type}
                    onValueChange={(value) =>
                      updateSymptomLink(index, {
                        relationship_type: value as "helps" | "worsens",
                      })
                    }
                  >
                    <SelectTrigger className="h-9 w-[120px]">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="helps">Helps</SelectItem>
                      <SelectItem value="worsens">Worsens</SelectItem>
                    </SelectContent>
                  </Select>
                  <Input
                    value={link.reason ?? ""}
                    onChange={(e) => updateSymptomLink(index, { reason: e.target.value })}
                    placeholder="Reason (optional)"
                    className="h-9 flex-1 min-w-[200px]"
                  />
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => removeSymptomLink(index)}
                  >
                    Remove
                  </Button>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Actions */}
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="text-xs text-[hsl(var(--text-tertiary))]">
            {isEditing
              ? "Metadata is updated automatically when you save."
              : "Metadata will be set on first save."}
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

      {/* Delete Dialog */}
      <AlertDialog
        open={Boolean(deleteTarget)}
        onOpenChange={(open) => {
          if (!open) setDeleteTarget(null);
        }}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete food</AlertDialogTitle>
            <AlertDialogDescription>
              This will permanently remove {deleteTarget?.name ?? "this entry"}. This cannot be
              undone.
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

export default FoodsPage;



