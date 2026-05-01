import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import AdminShell from "@/layouts/AdminShell";
import { adminApi } from "../api/adminApi";
import { generateFoodCategoryId } from "../utils/idGenerator";
import { getErrorMessage } from "../utils/errorMessage";
import { getValidationMessage } from "../utils/validationMessage";
import type { CategoryStatus, FoodCategory, FoodCategoryPayload } from "../types";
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

const statusOptions: CategoryStatus[] = ["active", "deprecated"];

type FormErrors = Partial<Record<keyof FoodCategoryPayload, string>>;

type FormState = {
  id: string;
  name: string;
  description: string;
  icon: string;
  display_order: number;
  status: CategoryStatus;
};

const createEmptyForm = (): FormState => ({
  id: "",
  name: "",
  description: "",
  icon: "",
  display_order: 0,
  status: "active",
});

const FoodCategoriesPage = () => {
  const [categories, setCategories] = useState<FoodCategory[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");
  const [formState, setFormState] = useState<FormState>(createEmptyForm());
  const [errors, setErrors] = useState<FormErrors>({});
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<FoodCategory | null>(null);
  const [isSaving, setIsSaving] = useState(false);

  const isEditing = Boolean(selectedId);
  const existingIds = useMemo(() => categories.map((cat) => cat.id), [categories]);

  const filteredCategories = useMemo(() => {
    if (!searchTerm.trim()) return categories;
    const query = searchTerm.trim().toLowerCase();
    return categories.filter(
      (cat) =>
        cat.id.toLowerCase().includes(query) || cat.name.toLowerCase().includes(query)
    );
  }, [categories, searchTerm]);

  useEffect(() => {
    if (isEditing) return;
    const generated = generateFoodCategoryId(formState.name, existingIds);
    if (generated !== formState.id) {
      setFormState((prev) => ({ ...prev, id: generated }));
    }
  }, [formState.name, existingIds, isEditing, formState.id]);

  const loadData = async () => {
    setIsLoading(true);
    try {
      const data = await adminApi.listFoodCategories();
      setCategories(data);
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to load food categories"));
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const resetForm = () => {
    setFormState(createEmptyForm());
    setErrors({});
    setSelectedId(null);
  };

  const handleEdit = (category: FoodCategory) => {
    setSelectedId(category.id);
    setFormState({
      id: category.id,
      name: category.name,
      description: category.description ?? "",
      icon: category.icon ?? "",
      display_order: category.display_order,
      status: category.status,
    });
    setErrors({});
  };

  const validateForm = (payload: FoodCategoryPayload): FormErrors => {
    const nextErrors: FormErrors = {};
    if (!payload.name?.trim()) {
      nextErrors.name = "Name is required";
    }
    return nextErrors;
  };

  const handleSave = async () => {
    const payload: FoodCategoryPayload = {
      id: formState.id,
      name: formState.name,
      description: formState.description.trim() || undefined,
      icon: formState.icon.trim() || undefined,
      display_order: formState.display_order,
      status: formState.status,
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
        const updated = await adminApi.updateFoodCategory(selectedId, payload);
        setCategories((prev) =>
          prev.map((item) => (item.id === updated.id ? updated : item))
        );
        toast("Saved");
      } else {
        const created = await adminApi.createFoodCategory(payload);
        setCategories((prev) => [...prev, created]);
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
      const result = await adminApi.deleteFoodCategory(deleteTarget.id);
      setCategories((prev) => prev.filter((item) => item.id !== deleteTarget.id));
      if (selectedId === deleteTarget.id) {
        resetForm();
      }
      toast(result?.message ?? "Deleted");
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Cannot delete category"));
    } finally {
      setDeleteTarget(null);
    }
  };

  return (
    <AdminShell
      title="Food Categories"
      description="Manage categories for organizing foods (e.g., Fruits, Vegetables, Grains)."
      actions={
        <div className="flex items-center gap-2">
          <Button variant="outline" asChild>
            <Link to="/foods">Foods</Link>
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
              placeholder="Search by ID or name"
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
              className="max-w-md"
            />
            <Button variant="outline" onClick={loadData} disabled={isLoading}>
              Refresh
            </Button>
          </div>
          <Button onClick={resetForm}>+ Add Category</Button>
        </div>

        <div className="rounded-[16px] border border-[hsl(var(--stroke-200))] overflow-hidden">
          <Table>
            <TableHeader>
              <TableRow className="bg-[hsl(var(--surface-2))]">
                <TableHead>ID</TableHead>
                <TableHead>Name</TableHead>
                <TableHead>Description</TableHead>
                <TableHead>Order</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredCategories.length === 0 ? (
                <TableRow>
                  <TableCell
                    colSpan={6}
                    className="text-center text-sm text-[hsl(var(--text-tertiary))]"
                  >
                    {isLoading ? "Loading categories..." : "No categories found"}
                  </TableCell>
                </TableRow>
              ) : (
                filteredCategories.map((cat) => (
                  <TableRow key={cat.id}>
                    <TableCell className="text-sm text-[hsl(var(--text-primary))]">
                      {cat.id}
                    </TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-primary))]">
                      {cat.name}
                    </TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-secondary))] max-w-[200px] truncate">
                      {cat.description ?? "-"}
                    </TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-secondary))]">
                      {cat.display_order}
                    </TableCell>
                    <TableCell>
                      <span
                        className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${
                          cat.status === "active"
                            ? "bg-green-100 text-green-800"
                            : "bg-red-100 text-red-800"
                        }`}
                      >
                        {cat.status}
                      </span>
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="inline-flex gap-2">
                        <Button size="sm" variant="outline" onClick={() => handleEdit(cat)}>
                          Edit
                        </Button>
                        <Button
                          size="sm"
                          variant="destructive"
                          onClick={() => setDeleteTarget(cat)}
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
            {isEditing ? `Editing ${formState.id}` : "Create a new food category"}
          </p>
          <h3 className="text-[20px] font-semibold text-[hsl(var(--text-primary))]">
            Category Details
          </h3>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">ID</label>
            <Input value={formState.id} readOnly className="opacity-70" />
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">
              Name *
            </label>
            <Input
              value={formState.name}
              onChange={(event) =>
                setFormState((prev) => ({ ...prev, name: event.target.value }))
              }
              aria-invalid={Boolean(errors.name)}
            />
            {errors.name && (
              <p className="text-xs text-[hsl(var(--danger))] mt-1">{errors.name}</p>
            )}
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">
              Display Order
            </label>
            <Input
              type="number"
              value={formState.display_order}
              onChange={(event) =>
                setFormState((prev) => ({
                  ...prev,
                  display_order: parseInt(event.target.value) || 0,
                }))
              }
            />
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">
              Status
            </label>
            <Select
              value={formState.status}
              onValueChange={(value) =>
                setFormState((prev) => ({ ...prev, status: value as CategoryStatus }))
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

        <div>
          <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">
            Description
          </label>
          <Textarea
            value={formState.description}
            onChange={(event) =>
              setFormState((prev) => ({ ...prev, description: event.target.value }))
            }
            placeholder="Optional description of this food category..."
            className="min-h-[100px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px]"
          />
        </div>

        <div>
          <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">
            Icon
          </label>
          <Input
            value={formState.icon}
            onChange={(event) =>
              setFormState((prev) => ({ ...prev, icon: event.target.value }))
            }
            placeholder="Optional icon identifier (e.g., 'apple', 'carrot')"
          />
        </div>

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
            <AlertDialogTitle>Delete food category</AlertDialogTitle>
            <AlertDialogDescription>
              This will permanently remove {deleteTarget?.name ?? "this category"}. Foods using
              this category will no longer have a category assigned. This cannot be undone.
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

export default FoodCategoriesPage;
