import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AdminShell from "@/layouts/AdminShell";
import { adminApi } from "../api/adminApi";
import { generateRemedyId } from "../utils/idGenerator";
import { getErrorMessage } from "../utils/errorMessage";
import { getValidationMessage } from "../utils/validationMessage";
import type { Category, Remedy, RemedyActionType, RemedyPayload } from "../types";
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

const actionTypes: RemedyActionType[] = [
  "oral",
  "topical",
  "rest",
  "hydration",
  "diet",
  "exercise",
  "monitoring",
  "breathing",
  "other",
];

const parseList = (value: string) =>
  value
    .split(/[\n,]+/)
    .map((item) => item.trim())
    .filter(Boolean);

type FormErrors = Partial<Record<keyof RemedyPayload, string>>;

type RemedyFormState = {
  id: string;
  name: string;
  category_id: string;
  action_type: RemedyActionType;
  instructions: string;
  dosage_amount: string;
  duration: string;
};

const createEmptyForm = (): RemedyFormState => ({
  id: "",
  name: "",
  category_id: "",
  action_type: "oral",
  instructions: "",
  dosage_amount: "",
  duration: "",
});

const RemediesPage = () => {
  const [remedies, setRemedies] = useState<Remedy[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [categoryFilter, setCategoryFilter] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");
  const [formState, setFormState] = useState<RemedyFormState>(createEmptyForm());
  const [warningsText, setWarningsText] = useState("");
  const [errors, setErrors] = useState<FormErrors>({});
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Remedy | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const navigate = useNavigate();

  const isEditing = Boolean(selectedId);
  const existingIds = useMemo(() => remedies.map((remedy) => remedy.id), [remedies]);
  const selectedRemedy = useMemo(
    () => remedies.find((remedy) => remedy.id === selectedId) ?? null,
    [remedies, selectedId],
  );
  const categoryMap = useMemo(() => new Map(categories.map((category) => [category.id, category.name])), [categories]);

  const filteredRemedies = useMemo(() => {
    let results = remedies;
    if (categoryFilter) {
      results = results.filter((remedy) => remedy.category_id === categoryFilter);
    }
    if (!searchTerm.trim()) return results;
    const query = searchTerm.trim().toLowerCase();
    return results.filter((remedy) =>
      remedy.id.toLowerCase().includes(query) || remedy.name.toLowerCase().includes(query),
    );
  }, [remedies, searchTerm, categoryFilter]);

  useEffect(() => {
    if (isEditing) return;
    const generated = generateRemedyId(formState.name, existingIds);
    if (generated !== formState.id) {
      setFormState((prev) => ({ ...prev, id: generated }));
    }
  }, [formState.name, existingIds, isEditing, formState.id]);

  const loadData = async () => {
    setIsLoading(true);
    try {
      const [remedyData, categoryData] = await Promise.all([
        adminApi.listRemedies(),
        adminApi.listCategories(),
      ]);
      setRemedies(remedyData);
      setCategories(categoryData);
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to load remedies"));
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const resetForm = () => {
    setFormState(createEmptyForm());
    setWarningsText("");
    setErrors({});
    setSelectedId(null);
  };

  const handleEdit = (remedy: Remedy) => {
    setSelectedId(remedy.id);
    setFormState({
      id: remedy.id,
      name: remedy.name,
      category_id: remedy.category_id,
      action_type: remedy.action_type,
      instructions: remedy.instructions,
      dosage_amount: remedy.dosage_amount ?? "",
      duration: remedy.duration ?? "",
    });
    setWarningsText(remedy.warnings.join("\n"));
    setErrors({});
  };

  const validateForm = (payload: RemedyPayload): FormErrors => {
    const nextErrors: FormErrors = {};
    if (!payload.name.trim()) {
      nextErrors.name = "Name is required";
    }
    if (!payload.category_id) {
      nextErrors.category_id = "Category is required";
    }
    if (!payload.action_type) {
      nextErrors.action_type = "Action type is required";
    }
    if (!payload.instructions.trim()) {
      nextErrors.instructions = "Instructions are required";
    }
    return nextErrors;
  };

  const handleSave = async () => {
    const payload: RemedyPayload = {
      id: formState.id,
      name: formState.name,
      category_id: formState.category_id,
      action_type: formState.action_type,
      instructions: formState.instructions,
      dosage_amount: formState.dosage_amount.trim() || undefined,
      duration: formState.duration.trim() || undefined,
      warnings: parseList(warningsText),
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
        const updated = await adminApi.updateRemedy(selectedId, payload);
        setRemedies((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
        toast("Saved");
      } else {
        const created = await adminApi.createRemedy(payload);
        setRemedies((prev) => [...prev, created]);
        setSelectedId(created.id);
        setFormState({
          id: created.id,
          name: created.name,
          category_id: created.category_id,
          action_type: created.action_type,
          instructions: created.instructions,
          dosage_amount: created.dosage_amount ?? "",
          duration: created.duration ?? "",
        });
        setWarningsText(created.warnings.join("\n"));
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
      const result = await adminApi.deleteRemedy(deleteTarget.id);
      setRemedies((prev) => prev.filter((item) => item.id !== deleteTarget.id));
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

  return (
    <AdminShell
      title="Remedies"
      description="Add supportive remedies tied to a medical category."
      actions={
        <div className="flex items-center gap-2">
          <Button variant="outline" asChild>
            <Link to="/">Back</Link>
          </Button>
          <Button variant="outline" asChild>
            <a href="https://theinvisiblehealer.com/chat" target="_blank" rel="noopener noreferrer">Chat</a>
          </Button>
        </div>
      }
    >

      <div className="card-premium p-6 space-y-6">
        <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
          <div className="flex flex-1 flex-wrap items-center gap-3">
            <Input
              placeholder="Search by ID or name"
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
              className="max-w-md"
            />
            <Select
              value={categoryFilter || "all"}
              onValueChange={(value) => setCategoryFilter(value === "all" ? "" : value)}
            >
              <SelectTrigger className="h-11 w-[200px] rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                <SelectValue placeholder="All categories" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All categories</SelectItem>
                {categories.map((category) => (
                  <SelectItem key={category.id} value={category.id}>
                    {category.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Button variant="outline" onClick={loadData} disabled={isLoading}>
              Refresh
            </Button>
          </div>
          <Button onClick={resetForm}>+ Add Remedy</Button>
        </div>

        <div className="rounded-[16px] border border-[hsl(var(--stroke-200))] overflow-hidden">
          <Table>
            <TableHeader>
              <TableRow className="bg-[hsl(var(--surface-2))]">
                <TableHead>ID</TableHead>
                <TableHead>Name</TableHead>
                <TableHead>Category</TableHead>
                <TableHead>Action Type</TableHead>
                <TableHead>Updated</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredRemedies.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={6} className="text-center text-sm text-[hsl(var(--text-tertiary))]">
                    {isLoading ? "Loading remedies..." : "No remedies found"}
                  </TableCell>
                </TableRow>
              ) : (
                filteredRemedies.map((remedy) => (
                  <TableRow key={remedy.id}>
                    <TableCell className="text-sm text-[hsl(var(--text-primary))]">{remedy.id}</TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-primary))]">{remedy.name}</TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-secondary))]">
                      {categoryMap.get(remedy.category_id) ?? remedy.category_id}
                    </TableCell>
                    <TableCell className="text-xs uppercase tracking-wide text-[hsl(var(--text-secondary))]">
                      {remedy.action_type.replace(/_/g, " ")}
                    </TableCell>
                    <TableCell className="text-xs text-[hsl(var(--text-tertiary))]">
                      {remedy.metadata?.last_updated
                        ? new Date(remedy.metadata.last_updated).toLocaleDateString()
                        : "-"}
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="inline-flex gap-2">
                        <Button size="sm" variant="outline" onClick={() => handleEdit(remedy)}>
                          Edit
                        </Button>
                        <Button size="sm" variant="destructive" onClick={() => setDeleteTarget(remedy)}>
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
            {isEditing ? `Editing ${formState.id}` : "Create a new remedy"}
          </p>
          <h3 className="text-[20px] font-semibold text-[hsl(var(--text-primary))]">Remedy Details</h3>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">ID</label>
            <Input value={formState.id} readOnly className="opacity-70" />
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Category *</label>
            <Select
              value={formState.category_id || undefined}
              onValueChange={(value) => setFormState((prev) => ({ ...prev, category_id: value }))}
              disabled={categories.length === 0}
            >
              <SelectTrigger
                className="h-11 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]"
                aria-invalid={Boolean(errors.category_id)}
              >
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
            {categories.length === 0 && (
              <p className="text-xs text-[hsl(var(--text-tertiary))] mt-1">No categories available yet.</p>
            )}
            {errors.category_id && (
              <p className="text-xs text-[hsl(var(--danger))] mt-1">{errors.category_id}</p>
            )}
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Name *</label>
            <Input
              value={formState.name}
              onChange={(event) => setFormState((prev) => ({ ...prev, name: event.target.value }))}
              aria-invalid={Boolean(errors.name)}
            />
            {errors.name && <p className="text-xs text-[hsl(var(--danger))] mt-1">{errors.name}</p>}
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Action Type *</label>
            <Select
              value={formState.action_type}
              onValueChange={(value) => setFormState((prev) => ({ ...prev, action_type: value as RemedyActionType }))}
            >
              <SelectTrigger
                className="h-11 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]"
                aria-invalid={Boolean(errors.action_type)}
              >
                <SelectValue placeholder="Select action type" />
              </SelectTrigger>
              <SelectContent>
                {actionTypes.map((type) => (
                  <SelectItem key={type} value={type}>
                    {type.replace(/_/g, " ")}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {errors.action_type && (
              <p className="text-xs text-[hsl(var(--danger))] mt-1">{errors.action_type}</p>
            )}
          </div>
        </div>

        <div>
          <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Instructions *</label>
          <Textarea
            value={formState.instructions}
            onChange={(event) => setFormState((prev) => ({ ...prev, instructions: event.target.value }))}
            className="min-h-[140px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px]"
            aria-invalid={Boolean(errors.instructions)}
          />
          {errors.instructions && (
            <p className="text-xs text-[hsl(var(--danger))] mt-1">{errors.instructions}</p>
          )}
        </div>

        {isEditing && selectedRemedy && (
          <ContentEditorCallout
            label="Detailed remedy content"
            hasContent={Boolean(selectedRemedy.content_html || selectedRemedy.content_text)}
            onWrite={() => navigate(`/content/remedies/${selectedRemedy.id}`)}
          />
        )}

        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Dosage Amount</label>
            <Input
              value={formState.dosage_amount}
              onChange={(event) => setFormState((prev) => ({ ...prev, dosage_amount: event.target.value }))}
              placeholder="e.g., 1 cup"
            />
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Duration</label>
            <Input
              value={formState.duration}
              onChange={(event) => setFormState((prev) => ({ ...prev, duration: event.target.value }))}
              placeholder="e.g., 3 days"
            />
          </div>
        </div>

        <div>
          <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Warnings</label>
          <Textarea
            value={warningsText}
            onChange={(event) => setWarningsText(event.target.value)}
            placeholder="Add one warning per line"
            className="min-h-[120px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px]"
          />
        </div>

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
            <AlertDialogTitle>Delete remedy</AlertDialogTitle>
            <AlertDialogDescription>
              This will permanently remove {deleteTarget?.name ?? "this entry"}. This cannot be undone.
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

export default RemediesPage;
