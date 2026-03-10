import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AdminShell from "@/layouts/AdminShell";
import ContentEditorCallout from "../components/ContentEditorCallout";
import { adminApi } from "../api/adminApi";
import { generateProductId } from "../utils/idGenerator";
import { getErrorMessage } from "../utils/errorMessage";
import { getValidationMessage } from "../utils/validationMessage";
import type { Category, Product, ProductFlags, ProductFormulationItem, ProductPayload } from "../types";
import { Button } from "@/shared/components/ui/button";
import { Input } from "@/shared/components/ui/input";
import { Textarea } from "@/shared/components/ui/textarea";
import { Switch } from "@/shared/components/ui/switch";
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

const parseList = (value: string) =>
  value
    .split(/[\n,]+/)
    .map((item) => item.trim())
    .filter(Boolean);

type FormErrors = Partial<Record<keyof ProductPayload, string>>;

type ProductFormState = {
  id: string;
  name: string;
  brand: string;
  category_id: string;
  npn: string;
  recommended_dosage: string;
  duration_of_use: string;
  directions: string;
  flags: ProductFlags;
};

const createEmptyForm = (): ProductFormState => ({
  id: "",
  name: "",
  brand: "",
  category_id: "",
  npn: "",
  recommended_dosage: "",
  duration_of_use: "",
  directions: "",
  flags: {
    educational_only: false,
    rx_reference: false,
  },
});

const ProductsPage = () => {
  const [products, setProducts] = useState<Product[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [categoryFilter, setCategoryFilter] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");
  const [formState, setFormState] = useState<ProductFormState>(createEmptyForm());
  const [formulationItems, setFormulationItems] = useState<ProductFormulationItem[]>([]);
  const [warningsText, setWarningsText] = useState("");
  const [imageUrlsText, setImageUrlsText] = useState("");
  const [errors, setErrors] = useState<FormErrors>({});
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Product | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const navigate = useNavigate();

  const isEditing = Boolean(selectedId);
  const existingIds = useMemo(() => products.map((product) => product.id), [products]);
  const categoryMap = useMemo(() => new Map(categories.map((category) => [category.id, category.name])), [categories]);
  const selectedProduct = useMemo(
    () => products.find((product) => product.id === selectedId) ?? null,
    [products, selectedId],
  );

  const filteredProducts = useMemo(() => {
    let results = products;
    if (categoryFilter) {
      results = results.filter((product) => product.category_id === categoryFilter);
    }
    if (!searchTerm.trim()) return results;
    const query = searchTerm.trim().toLowerCase();
    return results.filter((product) =>
      product.id.toLowerCase().includes(query) || product.name.toLowerCase().includes(query),
    );
  }, [products, searchTerm, categoryFilter]);

  useEffect(() => {
    if (isEditing) return;
    const generated = generateProductId(formState.name, existingIds);
    if (generated !== formState.id) {
      setFormState((prev) => ({ ...prev, id: generated }));
    }
  }, [formState.name, existingIds, isEditing, formState.id]);

  const loadData = async () => {
    setIsLoading(true);
    try {
      const [productData, categoryData] = await Promise.all([
        adminApi.listProducts(),
        adminApi.listCategories(),
      ]);
      setProducts(productData);
      setCategories(categoryData);
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to load products"));
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const resetForm = () => {
    setFormState(createEmptyForm());
    setFormulationItems([]);
    setWarningsText("");
    setImageUrlsText("");
    setErrors({});
    setSelectedId(null);
  };

  const handleEdit = (product: Product) => {
    setSelectedId(product.id);
    setFormState({
      id: product.id,
      name: product.name,
      brand: product.brand ?? "",
      category_id: product.category_id,
      npn: product.npn ?? "",
      recommended_dosage: product.recommended_dosage ?? "",
      duration_of_use: product.duration_of_use ?? "",
      directions: product.directions ?? "",
      flags: product.flags ?? { educational_only: false, rx_reference: false },
    });
    setFormulationItems(product.formulation ?? []);
    setWarningsText(product.warnings.join("\n"));
    setImageUrlsText((product.image_urls ?? []).join("\n"));
    setErrors({});
  };

  const validateForm = (payload: ProductPayload, formulation: ProductFormulationItem[]): FormErrors => {
    const nextErrors: FormErrors = {};
    if (!payload.name.trim()) {
      nextErrors.name = "Name is required";
    }
    if (!payload.category_id) {
      nextErrors.category_id = "Category is required";
    }
    if (formulation.some((item) => !item.ingredient.trim() || !item.amount.trim())) {
      nextErrors.formulation = "Each formulation row needs ingredient and amount";
    }
    return nextErrors;
  };

  const handleSave = async () => {
    const cleanedFormulation = formulationItems
      .map((item) => ({
        ingredient: item.ingredient.trim(),
        amount: item.amount.trim(),
      }))
      .filter((item) => item.ingredient || item.amount);

    const payload: ProductPayload = {
      id: formState.id,
      name: formState.name,
      brand: formState.brand.trim() || undefined,
      category_id: formState.category_id,
      npn: formState.npn.trim() || undefined,
      formulation: cleanedFormulation,
      warnings: parseList(warningsText),
      image_urls: parseList(imageUrlsText),
      recommended_dosage: formState.recommended_dosage.trim() || undefined,
      duration_of_use: formState.duration_of_use.trim() || undefined,
      directions: formState.directions.trim() || undefined,
      flags: formState.flags,
    };

    const validationErrors = validateForm(payload, cleanedFormulation);
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) {
      toast(getValidationMessage(validationErrors));
      return;
    }

    setIsSaving(true);
    try {
      if (isEditing && selectedId) {
        const updated = await adminApi.updateProduct(selectedId, payload);
        setProducts((prev) => prev.map((item) => (item.id === updated.id ? updated : item)));
        toast("Saved");
      } else {
        const created = await adminApi.createProduct(payload);
        setProducts((prev) => [...prev, created]);
        setSelectedId(created.id);
        setFormState({
          id: created.id,
          name: created.name,
          brand: created.brand ?? "",
          category_id: created.category_id,
          npn: created.npn ?? "",
          recommended_dosage: created.recommended_dosage ?? "",
          duration_of_use: created.duration_of_use ?? "",
          directions: created.directions ?? "",
          flags: created.flags ?? { educational_only: false, rx_reference: false },
        });
        setFormulationItems(created.formulation ?? []);
        setWarningsText(created.warnings.join("\n"));
        setImageUrlsText((created.image_urls ?? []).join("\n"));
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
      const result = await adminApi.deleteProduct(deleteTarget.id);
      setProducts((prev) => prev.filter((item) => item.id !== deleteTarget.id));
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
      title="Products"
      description="Manage product references."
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
          <Button onClick={resetForm}>+ Add Product</Button>
        </div>

        <div className="rounded-[16px] border border-[hsl(var(--stroke-200))] overflow-hidden">
          <Table>
            <TableHeader>
              <TableRow className="bg-[hsl(var(--surface-2))]">
                <TableHead>ID</TableHead>
                <TableHead>Name</TableHead>
                <TableHead>Brand</TableHead>
                <TableHead>Updated</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredProducts.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={5} className="text-center text-sm text-[hsl(var(--text-tertiary))]">
                    {isLoading ? "Loading products..." : "No products found"}
                  </TableCell>
                </TableRow>
              ) : (
                filteredProducts.map((product) => (
                  <TableRow key={product.id}>
                    <TableCell className="text-sm text-[hsl(var(--text-primary))]">{product.id}</TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-primary))]">{product.name}</TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-secondary))]">
                      {product.brand ?? "-"}
                    </TableCell>
                    <TableCell className="text-xs text-[hsl(var(--text-tertiary))]">
                      {product.metadata?.last_updated
                        ? new Date(product.metadata.last_updated).toLocaleDateString()
                        : "-"}
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="inline-flex gap-2">
                        <Button size="sm" variant="outline" onClick={() => handleEdit(product)}>
                          Edit
                        </Button>
                        <Button size="sm" variant="destructive" onClick={() => setDeleteTarget(product)}>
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
            {isEditing ? `Editing ${formState.id}` : "Create a new product"}
          </p>
          <h3 className="text-[20px] font-semibold text-[hsl(var(--text-primary))]">Product Details</h3>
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
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Brand</label>
            <Input
              value={formState.brand}
              onChange={(event) => setFormState((prev) => ({ ...prev, brand: event.target.value }))}
            />
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">NPN</label>
            <Input
              value={formState.npn}
              onChange={(event) => setFormState((prev) => ({ ...prev, npn: event.target.value }))}
            />
          </div>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Recommended Dosage</label>
            <Input
              value={formState.recommended_dosage}
              onChange={(event) => setFormState((prev) => ({ ...prev, recommended_dosage: event.target.value }))}
            />
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Duration of Use</label>
            <Input
              value={formState.duration_of_use}
              onChange={(event) => setFormState((prev) => ({ ...prev, duration_of_use: event.target.value }))}
            />
          </div>
        </div>

        <div>
          <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Directions</label>
          <Textarea
            value={formState.directions}
            onChange={(event) => setFormState((prev) => ({ ...prev, directions: event.target.value }))}
            className="min-h-[140px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px]"
          />
        </div>

        <div>
          <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Product Images (URLs)</label>
          <Textarea
            value={imageUrlsText}
            onChange={(event) => setImageUrlsText(event.target.value)}
            placeholder="Add one image URL per line"
            className="min-h-[120px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px]"
          />
        </div>

        {isEditing && selectedProduct && (
          <ContentEditorCallout
            label="Detailed product content"
            hasContent={Boolean(selectedProduct.content_html || selectedProduct.content_text)}
            onWrite={() => navigate(`/content/products/${selectedProduct.id}`)}
          />
        )}

        <div className="space-y-3">
          <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Formulation</label>
          {formulationItems.length === 0 && (
            <p className="text-xs text-[hsl(var(--text-tertiary))]">No formulation rows yet.</p>
          )}
          <div className="space-y-2">
            {formulationItems.map((item, index) => (
              <div key={index} className="flex flex-wrap items-center gap-2">
                <Input
                  value={item.ingredient}
                  onChange={(event) => {
                    const value = event.target.value;
                    setFormulationItems((prev) =>
                      prev.map((row, idx) => (idx === index ? { ...row, ingredient: value } : row)),
                    );
                  }}
                  placeholder="Ingredient"
                  className="flex-1 min-w-[180px]"
                />
                <Input
                  value={item.amount}
                  onChange={(event) => {
                    const value = event.target.value;
                    setFormulationItems((prev) =>
                      prev.map((row, idx) => (idx === index ? { ...row, amount: value } : row)),
                    );
                  }}
                  placeholder="Amount"
                  className="flex-1 min-w-[140px]"
                />
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => setFormulationItems((prev) => prev.filter((_, idx) => idx !== index))}
                >
                  Remove
                </Button>
              </div>
            ))}
          </div>
          <Button
            type="button"
            variant="outline"
            onClick={() => setFormulationItems((prev) => [...prev, { ingredient: "", amount: "" }])}
          >
            + Add Ingredient
          </Button>
          {errors.formulation && <p className="text-xs text-[hsl(var(--danger))]">{errors.formulation}</p>}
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

        <div className="grid gap-4 md:grid-cols-2">
          <div className="flex items-center justify-between rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] px-4 py-3">
            <div>
              <p className="text-sm text-[hsl(var(--text-primary))]">Educational Only</p>
              <p className="text-xs text-[hsl(var(--text-tertiary))]">Flag for non-commercial guidance.</p>
            </div>
            <Switch
              checked={formState.flags.educational_only}
              onCheckedChange={(checked) =>
                setFormState((prev) => ({
                  ...prev,
                  flags: { ...prev.flags, educational_only: checked },
                }))
              }
            />
          </div>
          <div className="flex items-center justify-between rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] px-4 py-3">
            <div>
              <p className="text-sm text-[hsl(var(--text-primary))]">Rx Reference</p>
              <p className="text-xs text-[hsl(var(--text-tertiary))]">Use for prescription-only context.</p>
            </div>
            <Switch
              checked={formState.flags.rx_reference}
              onCheckedChange={(checked) =>
                setFormState((prev) => ({
                  ...prev,
                  flags: { ...prev.flags, rx_reference: checked },
                }))
              }
            />
          </div>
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
            <AlertDialogTitle>Delete product</AlertDialogTitle>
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

export default ProductsPage;
