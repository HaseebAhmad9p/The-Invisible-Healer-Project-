import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AdminShell from "@/layouts/AdminShell";
import { adminApi } from "../api/adminApi";
import { generateCategoryId } from "../utils/idGenerator";
import { getErrorMessage } from "../utils/errorMessage";
import { getValidationMessage } from "../utils/validationMessage";
import type { Category, CategoryPayload, CategoryStatus } from "../types";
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

const statusOptions: CategoryStatus[] = ["active", "deprecated"];

type FormErrors = Partial<Record<keyof CategoryPayload, string>>;

type CategoryFormState = {
  id: string;
  name: string;
  description: string;
  status: CategoryStatus;
  parent_category_id: string;
};

const createEmptyForm = (): CategoryFormState => ({
  id: "",
  name: "",
  description: "",
  status: "active",
  parent_category_id: "",
});

const CategoriesPage = () => {
  const [categories, setCategories] = useState<Category[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");
  const [formState, setFormState] = useState<CategoryFormState>(createEmptyForm());
  const [errors, setErrors] = useState<FormErrors>({});
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Category | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [expandedIds, setExpandedIds] = useState<Set<string>>(new Set());
  const navigate = useNavigate();

  const isEditing = Boolean(selectedId);
  const existingIds = useMemo(() => categories.map((category) => category.id), [categories]);
  const selectedCategory = useMemo(
    () => categories.find((category) => category.id === selectedId) ?? null,
    [categories, selectedId],
  );
  const parentOptions = useMemo(
    () =>
      categories
        .filter((category) => category.id !== formState.id)
        .sort((a, b) => a.name.localeCompare(b.name)),
    [categories, formState.id],
  );

  const categoryById = useMemo(() => new Map(categories.map((category) => [category.id, category])), [categories]);

  const childrenByParent = useMemo(() => {
    const map = new Map<string, Category[]>();
    categories.forEach((category) => {
      const parentId = category.parent_category_id ?? "";
      const group = map.get(parentId);
      if (group) {
        group.push(category);
      } else {
        map.set(parentId, [category]);
      }
    });
    for (const group of map.values()) {
      group.sort((a, b) => a.name.localeCompare(b.name));
    }
    return map;
  }, [categories]);

  const rootCategories = useMemo(() => {
    const roots = categories.filter(
      (category) => !category.parent_category_id || !categoryById.has(category.parent_category_id),
    );
    return roots.sort((a, b) => a.name.localeCompare(b.name));
  }, [categories, categoryById]);

  const searchContext = useMemo(() => {
    const query = searchTerm.trim().toLowerCase();
    if (!query) {
      return { visibleIds: null as Set<string> | null, autoExpandedIds: null as Set<string> | null };
    }
    const visibleIds = new Set<string>();
    const autoExpandedIds = new Set<string>();
    categories
      .filter((category) =>
        category.id.toLowerCase().includes(query) || category.name.toLowerCase().includes(query),
      )
      .forEach((category) => {
        let current: Category | undefined = category;
        const seen = new Set<string>();
        while (current && !seen.has(current.id)) {
          seen.add(current.id);
          visibleIds.add(current.id);
          const parentId = current.parent_category_id;
          if (!parentId) {
            break;
          }
          autoExpandedIds.add(parentId);
          current = categoryById.get(parentId);
        }
      });
    return { visibleIds, autoExpandedIds };
  }, [categories, categoryById, searchTerm]);

  const expandedSet = useMemo(
    () => (searchContext.autoExpandedIds ? searchContext.autoExpandedIds : expandedIds),
    [expandedIds, searchContext.autoExpandedIds],
  );

  const getVisibleChildren = useCallback(
    (categoryId: string) => {
      const children = childrenByParent.get(categoryId) ?? [];
      const visibleIds = searchContext.visibleIds;
      if (!visibleIds) return children;
      return children.filter((child) => visibleIds.has(child.id));
    },
    [childrenByParent, searchContext.visibleIds],
  );

  const treeRows = useMemo(() => {
    const rows: Array<{ category: Category; depth: number }> = [];
    const buildRows = (nodes: Category[], depth: number, ancestry: Set<string>) => {
      nodes.forEach((category) => {
        if (searchContext.visibleIds && !searchContext.visibleIds.has(category.id)) {
          return;
        }
        rows.push({ category, depth });
        const children = getVisibleChildren(category.id);
        if (children.length === 0) return;
        if (!expandedSet.has(category.id)) return;
        if (ancestry.has(category.id)) return;
        ancestry.add(category.id);
        buildRows(children, depth + 1, ancestry);
        ancestry.delete(category.id);
      });
    };
    buildRows(rootCategories, 0, new Set());
    return rows;
  }, [expandedSet, getVisibleChildren, rootCategories, searchContext.visibleIds]);

  useEffect(() => {
    if (isEditing) return;
    const generated = generateCategoryId(formState.name, existingIds);
    if (generated !== formState.id) {
      setFormState((prev) => ({ ...prev, id: generated }));
    }
  }, [formState.name, existingIds, isEditing, formState.id]);

  const loadData = async () => {
    setIsLoading(true);
    try {
      const data = await adminApi.listCategories();
      setCategories(data);
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to load categories"));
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

  const toggleExpanded = (categoryId: string) => {
    setExpandedIds((prev) => {
      const next = new Set(prev);
      if (next.has(categoryId)) {
        next.delete(categoryId);
      } else {
        next.add(categoryId);
      }
      return next;
    });
  };

  const handleEdit = (category: Category) => {
    setSelectedId(category.id);
    setFormState({
      id: category.id,
      name: category.name,
      description: category.description ?? "",
      status: category.status ?? "active",
      parent_category_id: category.parent_category_id ?? "",
    });
    setErrors({});
  };

  const validateForm = (payload: CategoryPayload): FormErrors => {
    const nextErrors: FormErrors = {};
    if (!payload.name.trim()) {
      nextErrors.name = "Name is required";
    }
    if (payload.parent_category_id && payload.parent_category_id === payload.id) {
      nextErrors.parent_category_id = "Parent category cannot be the category itself";
    }
    return nextErrors;
  };

  const handleSave = async () => {
    const payload: CategoryPayload = {
      id: formState.id,
      name: formState.name,
      description: formState.description.trim() || undefined,
      parent_category_id: formState.parent_category_id || null,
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
        const updated = await adminApi.updateCategory(selectedId, payload);
        setCategories((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
        toast("Saved");
      } else {
        const created = await adminApi.createCategory(payload);
        setCategories((prev) => [...prev, created]);
        setSelectedId(created.id);
        setFormState({
          id: created.id,
          name: created.name,
          description: created.description ?? "",
          status: created.status ?? "active",
          parent_category_id: created.parent_category_id ?? "",
        });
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
      const result = await adminApi.deleteCategory(deleteTarget.id);
      setCategories((prev) => prev.filter((item) => item.id !== deleteTarget.id));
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
      title="Categories"
      description="Maintain body system categories used across admin data."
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
          <div className="flex flex-1 items-center gap-3">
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
                <TableHead>Name</TableHead>
                <TableHead>ID</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Updated</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {treeRows.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={5} className="text-center text-sm text-[hsl(var(--text-tertiary))]">
                    {isLoading ? "Loading categories..." : "No categories found"}
                  </TableCell>
                </TableRow>
              ) : (
                treeRows.map(({ category, depth }) => {
                  const visibleChildren = getVisibleChildren(category.id);
                  const hasChildren = visibleChildren.length > 0;
                  const isExpanded = expandedSet.has(category.id);
                  return (
                    <TableRow key={category.id}>
                      <TableCell className="text-sm text-[hsl(var(--text-primary))]">
                        <div className="flex items-center gap-2" style={{ paddingLeft: `${depth * 16}px` }}>
                          {hasChildren ? (
                            <button
                              type="button"
                              onClick={() => toggleExpanded(category.id)}
                              aria-label={isExpanded ? "Collapse category" : "Expand category"}
                              aria-expanded={isExpanded}
                              className="flex h-6 w-6 items-center justify-center rounded-md border border-[hsl(var(--stroke-100))] text-xs text-[hsl(var(--text-secondary))] hover:bg-[hsl(var(--surface-2))]"
                            >
                              {isExpanded ? "▾" : "▸"}
                            </button>
                          ) : (
                            <span className="inline-block h-6 w-6" />
                          )}
                          <div className="flex flex-col">
                            <span>{category.name}</span>
                            {hasChildren && (
                              <span className="text-[11px] text-[hsl(var(--text-tertiary))]">
                                {visibleChildren.length} subcategor{visibleChildren.length === 1 ? "y" : "ies"}
                              </span>
                            )}
                          </div>
                        </div>
                      </TableCell>
                      <TableCell className="text-sm text-[hsl(var(--text-primary))]">{category.id}</TableCell>
                    <TableCell className="text-xs uppercase tracking-wide text-[hsl(var(--text-secondary))]">
                      {category.status ?? "—"}
                    </TableCell>
                    <TableCell className="text-xs text-[hsl(var(--text-tertiary))]">
                      {category.metadata?.last_updated
                        ? new Date(category.metadata.last_updated).toLocaleDateString()
                        : "—"}
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="inline-flex gap-2">
                        <Button size="sm" variant="outline" onClick={() => handleEdit(category)}>
                          Edit
                        </Button>
                        <Button size="sm" variant="destructive" onClick={() => setDeleteTarget(category)}>
                          Delete
                        </Button>
                      </div>
                    </TableCell>
                    </TableRow>
                  );
                })
              )}
            </TableBody>
          </Table>
        </div>
      </div>

      <div className="card-premium p-6 space-y-6">
        <div className="flex flex-col gap-1">
          <p className="text-sm text-[hsl(var(--text-secondary))]">
            {isEditing ? `Editing ${formState.id}` : "Create a new category"}
          </p>
          <h3 className="text-[20px] font-semibold text-[hsl(var(--text-primary))]">Category Details</h3>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">ID</label>
            <Input value={formState.id} readOnly className="opacity-70" />
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Status</label>
            <Select
              value={formState.status}
              onValueChange={(value) => setFormState((prev) => ({ ...prev, status: value as CategoryStatus }))}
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
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Parent Category</label>
            <Select
              value={formState.parent_category_id || "none"}
              onValueChange={(value) =>
                setFormState((prev) => ({ ...prev, parent_category_id: value === "none" ? "" : value }))
              }
            >
              <SelectTrigger
                className="h-11 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]"
                aria-invalid={Boolean(errors.parent_category_id)}
              >
                <SelectValue placeholder="No parent" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="none">No parent</SelectItem>
                {parentOptions.map((category) => (
                  <SelectItem key={category.id} value={category.id}>
                    {category.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            {errors.parent_category_id && (
              <p className="text-xs text-[hsl(var(--danger))] mt-1">{errors.parent_category_id}</p>
            )}
          </div>
          <div className="md:col-span-2">
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Name *</label>
            <Input
              value={formState.name}
              onChange={(event) => setFormState((prev) => ({ ...prev, name: event.target.value }))}
              aria-invalid={Boolean(errors.name)}
            />
            {errors.name && <p className="text-xs text-[hsl(var(--danger))] mt-1">{errors.name}</p>}
          </div>
        </div>

        <div>
          <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Description</label>
          <Textarea
            value={formState.description}
            onChange={(event) => setFormState((prev) => ({ ...prev, description: event.target.value }))}
            className="min-h-[120px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px]"
          />
        </div>

        {isEditing && selectedCategory && (
          <ContentEditorCallout
            label="Detailed category content"
            hasContent={Boolean(selectedCategory.content_html || selectedCategory.content_text)}
            onWrite={() => navigate(`/content/categories/${selectedCategory.id}`)}
          />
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
            <AlertDialogTitle>Delete category</AlertDialogTitle>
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

export default CategoriesPage;
