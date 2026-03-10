import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import AdminShell from "@/layouts/AdminShell";
import { adminApi } from "../api/adminApi";
import { generateRedFlagId } from "../utils/idGenerator";
import { getErrorMessage } from "../utils/errorMessage";
import { getValidationMessage } from "../utils/validationMessage";
import type { Category, RedFlag, RedFlagPayload, RedFlagUrgency, Symptom, SymptomLinkInfo } from "../types";
import LinkedSymptomsEditor from "../components/LinkedSymptomsEditor";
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

const urgencyOptions: RedFlagUrgency[] = ["clinician_soon", "urgent", "emergency"];

type FormErrors = Partial<Record<keyof RedFlagPayload, string>>;

type RedFlagFormState = {
  id: string;
  name: string;
  category_id: string;
  urgency: RedFlagUrgency;
  message: string;
};

const createEmptyForm = (): RedFlagFormState => ({
  id: "",
  name: "",
  category_id: "",
  urgency: "clinician_soon",
  message: "",
});

const RedFlagsPage = () => {
  const [redFlags, setRedFlags] = useState<RedFlag[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [symptoms, setSymptoms] = useState<Symptom[]>([]);
  const [categoryFilter, setCategoryFilter] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");
  const [formState, setFormState] = useState<RedFlagFormState>(createEmptyForm());
  const [linkedSymptoms, setLinkedSymptoms] = useState<SymptomLinkInfo[]>([]);
  const [errors, setErrors] = useState<FormErrors>({});
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<RedFlag | null>(null);
  const [isSaving, setIsSaving] = useState(false);

  const isEditing = Boolean(selectedId);
  const existingIds = useMemo(() => redFlags.map((flag) => flag.id), [redFlags]);
  const categoryMap = useMemo(() => new Map(categories.map((category) => [category.id, category.name])), [categories]);

  const filteredRedFlags = useMemo(() => {
    let results = redFlags;
    if (categoryFilter) {
      results = results.filter((flag) => flag.category_id === categoryFilter);
    }
    if (!searchTerm.trim()) return results;
    const query = searchTerm.trim().toLowerCase();
    return results.filter((flag) =>
      flag.id.toLowerCase().includes(query) || flag.name.toLowerCase().includes(query),
    );
  }, [redFlags, searchTerm, categoryFilter]);

  useEffect(() => {
    if (isEditing) return;
    const generated = generateRedFlagId(formState.name, existingIds);
    if (generated !== formState.id) {
      setFormState((prev) => ({ ...prev, id: generated }));
    }
  }, [formState.name, existingIds, isEditing, formState.id]);

  const loadData = async () => {
    setIsLoading(true);
    try {
      const [redFlagData, categoryData, symptomData] = await Promise.all([
        adminApi.listRedFlags(),
        adminApi.listCategories(),
        adminApi.listSymptoms(),
      ]);
      setRedFlags(redFlagData);
      setCategories(categoryData);
      setSymptoms(symptomData);
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to load red flags"));
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const resetForm = () => {
    setFormState(createEmptyForm());
    setLinkedSymptoms([]);
    setErrors({});
    setSelectedId(null);
  };

  const handleEdit = (flag: RedFlag) => {
    setSelectedId(flag.id);
    setFormState({
      id: flag.id,
      name: flag.name,
      category_id: flag.category_id,
      urgency: flag.urgency,
      message: flag.message,
    });
    setLinkedSymptoms(flag.linked_symptoms ?? []);
    setErrors({});
  };

  const validateForm = (payload: RedFlagPayload): FormErrors => {
    const nextErrors: FormErrors = {};
    if (!payload.name.trim()) {
      nextErrors.name = "Name is required";
    }
    if (!payload.category_id) {
      nextErrors.category_id = "Category is required";
    }
    if (!payload.urgency) {
      nextErrors.urgency = "Urgency is required";
    }
    if (!payload.message.trim()) {
      nextErrors.message = "Message is required";
    }
    return nextErrors;
  };

  const handleSave = async () => {
    const payload: RedFlagPayload = {
      id: formState.id,
      name: formState.name,
      category_id: formState.category_id,
      urgency: formState.urgency,
      message: formState.message,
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
        const updated = await adminApi.updateRedFlag(selectedId, payload);
        setRedFlags((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
        toast("Saved");
      } else {
        const created = await adminApi.createRedFlag(payload);
        setRedFlags((prev) => [...prev, created]);
        setSelectedId(created.id);
        setFormState({
          id: created.id,
          name: created.name,
          category_id: created.category_id,
          urgency: created.urgency,
          message: created.message,
        });
        setLinkedSymptoms(created.linked_symptoms ?? []);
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
      const result = await adminApi.deleteRedFlag(deleteTarget.id);
      setRedFlags((prev) => prev.filter((item) => item.id !== deleteTarget.id));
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
      title="Red Flags"
      description="Capture urgent safety warnings that should trigger immediate guidance."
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
          <Button onClick={resetForm}>+ Add Red Flag</Button>
        </div>

        <div className="rounded-[16px] border border-[hsl(var(--stroke-200))] overflow-hidden">
          <Table>
            <TableHeader>
              <TableRow className="bg-[hsl(var(--surface-2))]">
                <TableHead>ID</TableHead>
                <TableHead>Name</TableHead>
                <TableHead>Category</TableHead>
                <TableHead>Urgency</TableHead>
                <TableHead>Updated</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredRedFlags.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={6} className="text-center text-sm text-[hsl(var(--text-tertiary))]">
                    {isLoading ? "Loading red flags..." : "No red flags found"}
                  </TableCell>
                </TableRow>
              ) : (
                filteredRedFlags.map((flag) => (
                  <TableRow key={flag.id}>
                    <TableCell className="text-sm text-[hsl(var(--text-primary))]">{flag.id}</TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-primary))]">{flag.name}</TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-secondary))]">
                      {categoryMap.get(flag.category_id) ?? flag.category_id}
                    </TableCell>
                    <TableCell className="text-xs uppercase tracking-wide text-[hsl(var(--text-secondary))]">
                      {flag.urgency.replace(/_/g, " ")}
                    </TableCell>
                    <TableCell className="text-xs text-[hsl(var(--text-tertiary))]">
                      {flag.metadata?.last_updated
                        ? new Date(flag.metadata.last_updated).toLocaleDateString()
                        : "—"}
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="inline-flex gap-2">
                        <Button size="sm" variant="outline" onClick={() => handleEdit(flag)}>
                          Edit
                        </Button>
                        <Button size="sm" variant="destructive" onClick={() => setDeleteTarget(flag)}>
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
            {isEditing ? `Editing ${formState.id}` : "Create a new red flag"}
          </p>
          <h3 className="text-[20px] font-semibold text-[hsl(var(--text-primary))]">Red Flag Details</h3>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">ID</label>
            <Input value={formState.id} readOnly className="opacity-70" />
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Urgency *</label>
            <Select
              value={formState.urgency}
              onValueChange={(value) => setFormState((prev) => ({ ...prev, urgency: value as RedFlagUrgency }))}
            >
              <SelectTrigger
                className="h-11 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]"
                aria-invalid={Boolean(errors.urgency)}
              >
                <SelectValue placeholder="Select urgency" />
              </SelectTrigger>
              <SelectContent>
                {urgencyOptions.map((urgency) => (
                  <SelectItem key={urgency} value={urgency}>
                    {urgency.replace(/_/g, " ")}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {errors.urgency && <p className="text-xs text-[hsl(var(--danger))] mt-1">{errors.urgency}</p>}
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
            {errors.category_id && <p className="text-xs text-[hsl(var(--danger))] mt-1">{errors.category_id}</p>}
          </div>
        </div>

        <div>
          <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Message *</label>
          <Textarea
            value={formState.message}
            onChange={(event) => setFormState((prev) => ({ ...prev, message: event.target.value }))}
            className="min-h-[160px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px]"
            aria-invalid={Boolean(errors.message)}
          />
          {errors.message && <p className="text-xs text-[hsl(var(--danger))] mt-1">{errors.message}</p>}
        </div>

        <LinkedSymptomsEditor
          symptoms={symptoms}
          linkedSymptoms={linkedSymptoms}
          onChange={setLinkedSymptoms}
          showPriority={true}
        />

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
            <AlertDialogTitle>Delete red flag</AlertDialogTitle>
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

export default RedFlagsPage;
