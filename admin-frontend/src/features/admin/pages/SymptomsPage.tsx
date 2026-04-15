import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Plus, Trash2 } from "lucide-react";
import { EditorContent, useEditor } from "@tiptap/react";
import { TIPTAP_EXTENSIONS, stripHtml, MiniToolbar, IngredientEditor } from "../components/TipTapUtils";
import AdminShell from "@/layouts/AdminShell";
import ContentEditorCallout from "../components/ContentEditorCallout";
import { adminApi } from "../api/adminApi";
import { generateSymptomId } from "../utils/idGenerator";
import { getErrorMessage } from "../utils/errorMessage";
import { getValidationMessage } from "../utils/validationMessage";
import type {
  Category,
  Food,
  HealthIssueFoodLinkInput,
  IngredientDoc,
  Product,
  Remedy,
  Symptom,
  SymptomProductLinkInfo,
  SymptomRemedyLinkInfo,
  SymptomPayload,
  SymptomSummary,
} from "../types";
import { Button } from "@/shared/components/ui/button";
import { Input } from "@/shared/components/ui/input";
import { Textarea } from "@/shared/components/ui/textarea";
import { toast } from "@/shared/components/ui/sonner";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/shared/components/ui/dialog";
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
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from "@/shared/components/ui/tabs";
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

type FormErrors = Partial<Record<keyof SymptomPayload, string>>;

const toSymptomSummary = (symptom: Symptom): SymptomSummary => ({
  id: symptom.id,
  name: symptom.name,
  category_id: symptom.category_id,
  baseline_priority: symptom.baseline_priority,
  linked_product_ids: (symptom.linked_products ?? []).map((link) => link.product_id).filter(Boolean),
  linked_remedy_ids: (symptom.linked_remedies ?? []).map((link) => link.remedy_id).filter(Boolean),
  metadata: symptom.metadata,
});

type SymptomFormState = {
  id: string;
  name: string;
  category_id: string;
  overview: string;
  patient_phrases: string[];
  synonyms: string[];
  baseline_priority?: number;
  linked_products: SymptomProductLinkInfo[];
  linked_remedies: SymptomRemedyLinkInfo[];
  foods_to_include: HealthIssueFoodLinkInput[];
  foods_to_avoid: HealthIssueFoodLinkInput[];
};

const createEmptyForm = (): SymptomFormState => ({
  id: "",
  name: "",
  category_id: "",
  overview: "",
  patient_phrases: [],
  synonyms: [],
  baseline_priority: undefined,
  linked_products: [],
  linked_remedies: [],
  foods_to_include: [],
  foods_to_avoid: [],
});

const createLinkedProduct = (): SymptomProductLinkInfo => ({
  product_id: "",
  priority: undefined,
  notes: "",
  doc_html: "",
  doc_text: "",
  dosage: "",
  ingredient_docs: [],
});

const createLinkedRemedy = (): SymptomRemedyLinkInfo => ({
  remedy_id: "",
  priority: undefined,
  notes: "",
  doc_html: "",
  doc_text: "",
});

const createFoodLink = (): HealthIssueFoodLinkInput => ({
  food_id: "",
  relationship_type: "include",
  priority: 5,
  reason: "",
});

const ProductSymptomDocDialog = ({
  open,
  symptomName,
  product,
  initialDocHtml,
  initialIngredientDocs,
  initialDosage,
  onSave,
  onClose,
}: {
  open: boolean;
  symptomName: string;
  product?: Product;
  initialDocHtml: string;
  initialIngredientDocs: IngredientDoc[];
  initialDosage: string;
  onSave: (docHtml: string, docText: string, ingredientDocs: IngredientDoc[], dosage: string) => void;
  onClose: () => void;
}) => {
  const editor = useEditor({
    extensions: TIPTAP_EXTENSIONS,
    content: initialDocHtml || "",
  }, [open, initialDocHtml]);

  const [ingredientDocs, setIngredientDocs] = useState<IngredientDoc[]>([]);
  const [dosage, setDosage] = useState(initialDosage);
  const formulation = product?.formulation ?? [];

  useEffect(() => {
    setDosage(initialDosage);
    if (initialIngredientDocs.length > 0) {
      setIngredientDocs(initialIngredientDocs);
    } else if (formulation.length > 0) {
      setIngredientDocs(formulation.map((f) => ({ ingredient: f.ingredient, amount: f.amount })));
    } else {
      setIngredientDocs([]);
    }
  }, [open, initialIngredientDocs, initialDosage, formulation]);

  const handleIngredientUpdate = (ingredientName: string, html: string, text: string) => {
    setIngredientDocs((prev) =>
      prev.map((ing) =>
        ing.ingredient !== ingredientName ? ing : { ...ing, doc_html: html, doc_text: text },
      ),
    );
  };

  const handleSave = () => {
    const html = editor?.getHTML() ?? "";
    const text = stripHtml(html);
    onSave(html, text, ingredientDocs, dosage);
  };

  return (
    <Dialog open={open} onOpenChange={(isOpen) => { if (!isOpen) onClose(); }}>
      <DialogContent className="max-w-3xl max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Symptom Doc — {symptomName}</DialogTitle>
          <DialogDescription>
            Document how <strong>{product?.name ?? "this product"}</strong> relates to the symptom <strong>{symptomName}</strong>.
          </DialogDescription>
        </DialogHeader>

        <Tabs defaultValue="whole" className="w-full">
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="whole">Whole Product-Symptom Doc</TabsTrigger>
            <TabsTrigger value="ingredients">Per-Ingredient Docs</TabsTrigger>
          </TabsList>

          <TabsContent value="whole" className="mt-4 space-y-3">
            <p className="text-sm text-[hsl(var(--text-secondary))]">
              How does <strong>{product?.name ?? "this product"}</strong> help with <strong>{symptomName}</strong>?
            </p>
            <div className="rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] overflow-hidden">
              <MiniToolbar editor={editor} />
              <EditorContent editor={editor} className="prose prose-sm max-w-none p-3 min-h-[180px] focus-within:outline-none [&_.tiptap]:outline-none [&_.tiptap]:min-h-[160px]" />
            </div>
            <div>
              <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Dosage (for this symptom)</label>
              <Input
                placeholder="e.g. 1 capsule twice daily"
                value={dosage}
                onChange={(e) => setDosage(e.target.value)}
              />
            </div>
          </TabsContent>

          <TabsContent value="ingredients" className="mt-4 space-y-3">
            <p className="text-sm text-[hsl(var(--text-secondary))]">
              Per-ingredient documentation for <strong>{product?.name ?? "this product"}</strong> in the context of <strong>{symptomName}</strong>.
            </p>
            {ingredientDocs.length === 0 && (
              <p className="text-sm text-[hsl(var(--text-tertiary))]">
                This product has no ingredients in its formulation.
              </p>
            )}
            <div className="space-y-2 pl-2 border-l-2 border-[hsl(var(--stroke-200))]">
              {ingredientDocs.map((ing) => (
                <IngredientEditor
                  key={`symp-${ing.ingredient}`}
                  ingredient={ing.ingredient}
                  amount={ing.amount}
                  initialHtml={ing.doc_html ?? ""}
                  onUpdate={(html, text) => handleIngredientUpdate(ing.ingredient, html, text)}
                />
              ))}
            </div>
          </TabsContent>
        </Tabs>

        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button onClick={handleSave}>Save Document</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

const RemedySymptomDocDialog = ({
  open,
  symptomName,
  remedy,
  initialDocHtml,
  onSave,
  onClose,
}: {
  open: boolean;
  symptomName: string;
  remedy?: Remedy;
  initialDocHtml: string;
  onSave: (docHtml: string, docText: string) => void;
  onClose: () => void;
}) => {
  const editor = useEditor({
    extensions: TIPTAP_EXTENSIONS,
    content: initialDocHtml || "",
  }, [open, initialDocHtml]);

  const handleSave = () => {
    const html = editor?.getHTML() ?? "";
    const text = stripHtml(html);
    onSave(html, text);
  };

  return (
    <Dialog open={open} onOpenChange={(isOpen) => { if (!isOpen) onClose(); }}>
      <DialogContent className="max-w-3xl max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Symptom Doc — {symptomName}</DialogTitle>
          <DialogDescription>
            Document how <strong>{remedy?.name ?? "this remedy"}</strong> relates to the symptom <strong>{symptomName}</strong>.
          </DialogDescription>
        </DialogHeader>

        <div className="rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] overflow-hidden">
          <MiniToolbar editor={editor} />
          <EditorContent editor={editor} className="prose prose-sm max-w-none p-3 min-h-[220px] focus-within:outline-none [&_.tiptap]:outline-none [&_.tiptap]:min-h-[200px]" />
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button onClick={handleSave}>Save Document</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

// FoodDocDialog component (adapted from HealthIssuesPage)
const FoodDocDialog = ({
  open,
  foodName,
  relationshipType,
  symptomName,
  initialHtml,
  onSave,
  onClose,
}: {
  open: boolean;
  foodName: string;
  relationshipType: "include" | "avoid";
  symptomName: string;
  initialHtml: string;
  onSave: (html: string, text: string) => void;
  onClose: () => void;
}) => {
  const editor = useEditor({
    extensions: TIPTAP_EXTENSIONS,
    content: initialHtml || "",
  }, [open, initialHtml]);

  const handleSave = useCallback(() => {
    const html = editor?.getHTML() ?? "";
    const text = stripHtml(html);
    onSave(html, text);
  }, [editor, onSave]);

  return (
    <Dialog open={open} onOpenChange={(isOpen) => { if (!isOpen) onClose(); }}>
      <DialogContent className="max-w-3xl max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Food Doc — {foodName}</DialogTitle>
          <DialogDescription>
            Document why <strong>{foodName}</strong> should be {relationshipType === "include" ? "included for" : "avoided with"}{" "}
            <strong>{symptomName || "this symptom"}</strong>.
          </DialogDescription>
        </DialogHeader>

        <div className="rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] overflow-hidden">
          <MiniToolbar editor={editor} />
          <EditorContent editor={editor} className="prose prose-sm max-w-none p-3 min-h-[220px] focus-within:outline-none [&_.tiptap]:outline-none [&_.tiptap]:min-h-[200px]" />
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button onClick={handleSave}>Save Document</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

const SymptomsPage = () => {
  const [symptoms, setSymptoms] = useState<SymptomSummary[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [remedies, setRemedies] = useState<Remedy[]>([]);
  const [foods, setFoods] = useState<Food[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");
  const [formState, setFormState] = useState<SymptomFormState>(createEmptyForm());
  const [phrasesText, setPhrasesText] = useState("");
  const [synonymsText, setSynonymsText] = useState("");
  const [errors, setErrors] = useState<FormErrors>({});
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [selectedSymptom, setSelectedSymptom] = useState<Symptom | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<SymptomSummary | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [productDocIndex, setProductDocIndex] = useState<number | null>(null);
  const [remedyDocIndex, setRemedyDocIndex] = useState<number | null>(null);
  const [foodDocTarget, setFoodDocTarget] = useState<{ type: "include" | "avoid"; index: number } | null>(null);
  const navigate = useNavigate();

  const isEditing = Boolean(selectedId);
  const existingIds = useMemo(() => symptoms.map((symptom) => symptom.id), [symptoms]);
  const categoryMap = useMemo(() => new Map(categories.map((category) => [category.id, category.name])), [categories]);
  const foodMap = useMemo(() => new Map(foods.map((f) => [f.id, f.name])), [foods]);

  const filteredSymptoms = useMemo(() => {
    if (!searchTerm.trim()) return symptoms;
    const query = searchTerm.trim().toLowerCase();
    return symptoms.filter((symptom) =>
      symptom.id.toLowerCase().includes(query) || symptom.name.toLowerCase().includes(query),
    );
  }, [symptoms, searchTerm]);

  useEffect(() => {
    if (isEditing) return;
    const generated = generateSymptomId(formState.name, existingIds);
    if (generated !== formState.id) {
      setFormState((prev) => ({ ...prev, id: generated }));
    }
  }, [formState.name, existingIds, isEditing, formState.id]);

  const loadData = async () => {
    setIsLoading(true);
    try {
      const [symptomData, categoryData, productData, remedyData, foodData] = await Promise.all([
        adminApi.listSymptomSummaries(),
        adminApi.listCategories(),
        adminApi.listProducts(),
        adminApi.listRemedies(),
        adminApi.listFoods(),
      ]);
      setSymptoms(symptomData);
      setCategories(categoryData);
      setProducts(productData);
      setRemedies(remedyData);
      setFoods(foodData);
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to load symptoms"));
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const resetForm = () => {
    setFormState(createEmptyForm());
    setPhrasesText("");
    setSynonymsText("");
    setErrors({});
    setSelectedId(null);
    setSelectedSymptom(null);
    setProductDocIndex(null);
    setRemedyDocIndex(null);
    setFoodDocTarget(null);
  };

  const handleEdit = async (symptom: SymptomSummary) => {
    setIsLoading(true);
    try {
      const fullSymptom = await adminApi.getSymptom(symptom.id);
      setSelectedSymptom(fullSymptom);
      setSelectedId(fullSymptom.id);
      setFormState({
        id: fullSymptom.id,
        name: fullSymptom.name,
        category_id: fullSymptom.category_id,
        overview: fullSymptom.overview,
        patient_phrases: fullSymptom.patient_phrases,
        synonyms: fullSymptom.synonyms,
        baseline_priority: fullSymptom.baseline_priority,
        linked_products: fullSymptom.linked_products ?? [],
        linked_remedies: fullSymptom.linked_remedies ?? [],
        foods_to_include: (fullSymptom as any).foods_to_include ?? [],
        foods_to_avoid: (fullSymptom as any).foods_to_avoid ?? [],
      });
      setPhrasesText(fullSymptom.patient_phrases.join("\n"));
      setSynonymsText(fullSymptom.synonyms.join("\n"));
      setErrors({});
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to load symptom details"));
    } finally {
      setIsLoading(false);
    }
  };

  const validateForm = (payload: SymptomPayload): FormErrors => {
    const nextErrors: FormErrors = {};
    if (!payload.name.trim()) {
      nextErrors.name = "Name is required";
    }
    if (!payload.category_id) {
      nextErrors.category_id = "Category is required";
    }
    if (!payload.overview.trim()) {
      nextErrors.overview = "Overview is required";
    }
    if (payload.linked_products.some((link) => !link.product_id)) {
      nextErrors.linked_products = "Select a product for each linked product entry";
    } else {
      const productIds = payload.linked_products.map((link) => link.product_id);
      if (new Set(productIds).size !== productIds.length) {
        nextErrors.linked_products = "Each linked product must be unique";
      }
    }
    if (payload.linked_remedies.some((link) => !link.remedy_id)) {
      nextErrors.linked_remedies = "Select a remedy for each linked remedy entry";
    } else {
      const remedyIds = payload.linked_remedies.map((link) => link.remedy_id);
      if (new Set(remedyIds).size !== remedyIds.length) {
        nextErrors.linked_remedies = "Each linked remedy must be unique";
      }
    }
    // Foods are optional, no validation added here (mirroring health issue page)
    return nextErrors;
  };

  const addLinkedProduct = () => {
    setFormState((prev) => ({
      ...prev,
      linked_products: [...prev.linked_products, createLinkedProduct()],
    }));
  };

  const updateLinkedProduct = (index: number, patch: Partial<SymptomProductLinkInfo>) => {
    setFormState((prev) => ({
      ...prev,
      linked_products: prev.linked_products.map((item, idx) => (idx === index ? { ...item, ...patch } : item)),
    }));
  };

  const removeLinkedProduct = (index: number) => {
    setFormState((prev) => ({
      ...prev,
      linked_products: prev.linked_products.filter((_, idx) => idx !== index),
    }));
  };

  const addLinkedRemedy = () => {
    setFormState((prev) => ({
      ...prev,
      linked_remedies: [...prev.linked_remedies, createLinkedRemedy()],
    }));
  };

  const updateLinkedRemedy = (index: number, patch: Partial<SymptomRemedyLinkInfo>) => {
    setFormState((prev) => ({
      ...prev,
      linked_remedies: prev.linked_remedies.map((item, idx) => (idx === index ? { ...item, ...patch } : item)),
    }));
  };

  const removeLinkedRemedy = (index: number) => {
    setFormState((prev) => ({
      ...prev,
      linked_remedies: prev.linked_remedies.filter((_, idx) => idx !== index),
    }));
  };

  // Food handlers
  const addFoodToInclude = () => {
    setFormState((prev) => ({
      ...prev,
      foods_to_include: [...prev.foods_to_include, { ...createFoodLink(), relationship_type: "include" }],
    }));
  };

  const updateFoodToInclude = (index: number, patch: Partial<HealthIssueFoodLinkInput>) => {
    setFormState((prev) => ({
      ...prev,
      foods_to_include: prev.foods_to_include.map((item, idx) => (idx === index ? { ...item, ...patch } : item)),
    }));
  };

  const removeFoodToInclude = (index: number) => {
    setFormState((prev) => ({
      ...prev,
      foods_to_include: prev.foods_to_include.filter((_, idx) => idx !== index),
    }));
  };

  const addFoodToAvoid = () => {
    setFormState((prev) => ({
      ...prev,
      foods_to_avoid: [...prev.foods_to_avoid, { ...createFoodLink(), relationship_type: "avoid" }],
    }));
  };

  const updateFoodToAvoid = (index: number, patch: Partial<HealthIssueFoodLinkInput>) => {
    setFormState((prev) => ({
      ...prev,
      foods_to_avoid: prev.foods_to_avoid.map((item, idx) => (idx === index ? { ...item, ...patch } : item)),
    }));
  };

  const removeFoodToAvoid = (index: number) => {
    setFormState((prev) => ({
      ...prev,
      foods_to_avoid: prev.foods_to_avoid.filter((_, idx) => idx !== index),
    }));
  };

  const handleSave = async () => {
    const patient_phrases = parseList(phrasesText);
    const synonyms = parseList(synonymsText);
    const payload: SymptomPayload = {
      ...formState,
      patient_phrases,
      synonyms,
    };

    const validationErrors = validateForm(payload);
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) {
      toast(getValidationMessage(validationErrors));
      return;
    }

    setIsSaving(true);
    try {
      let saved: Symptom;
      if (isEditing && selectedId) {
        saved = await adminApi.updateSymptom(selectedId, payload);
        setSymptoms((prev) => prev.map((item) => (item.id === saved.id ? toSymptomSummary(saved) : item)));
      } else {
        saved = await adminApi.createSymptom(payload);
        setSymptoms((prev) => [...prev, toSymptomSummary(saved)]);
        setSelectedId(saved.id);
        setFormState({
          id: saved.id,
          name: saved.name,
          category_id: saved.category_id,
          overview: saved.overview,
          patient_phrases: saved.patient_phrases,
          synonyms: saved.synonyms,
          baseline_priority: saved.baseline_priority,
          linked_products: saved.linked_products ?? [],
          linked_remedies: saved.linked_remedies ?? [],
          foods_to_include: (saved as any).foods_to_include ?? [],
          foods_to_avoid: (saved as any).foods_to_avoid ?? [],
        });
        setPhrasesText(saved.patient_phrases.join("\n"));
        setSynonymsText(saved.synonyms.join("\n"));
      }
      setSelectedSymptom(saved);
      toast("Saved");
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
      const result = await adminApi.deleteSymptom(deleteTarget.id);
      setSymptoms((prev) => prev.filter((item) => item.id !== deleteTarget.id));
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
      title="Symptoms"
      description="Define symptom entities used across health issues."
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
          <Button onClick={resetForm}>+ Add Symptom</Button>
        </div>

        <div className="rounded-[16px] border border-[hsl(var(--stroke-200))] overflow-hidden">
          <Table>
            <TableHeader>
              <TableRow className="bg-[hsl(var(--surface-2))]">
                <TableHead>ID</TableHead>
                <TableHead>Name</TableHead>
                <TableHead>Category</TableHead>
                <TableHead>Updated</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredSymptoms.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={5} className="text-center text-sm text-[hsl(var(--text-tertiary))]">
                    {isLoading ? "Loading symptoms..." : "No symptoms found"}
                  </TableCell>
                </TableRow>
              ) : (
                filteredSymptoms.map((symptom) => (
                  <TableRow key={symptom.id}>
                    <TableCell className="text-sm text-[hsl(var(--text-primary))]">{symptom.id}</TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-primary))]">{symptom.name}</TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-secondary))]">
                      {categoryMap.get(symptom.category_id) ?? symptom.category_id}
                    </TableCell>
                    <TableCell className="text-xs text-[hsl(var(--text-tertiary))]">
                      {symptom.metadata?.last_updated
                        ? new Date(symptom.metadata.last_updated).toLocaleDateString()
                        : "—"}
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="inline-flex gap-2">
                        <Button size="sm" variant="outline" onClick={() => handleEdit(symptom)}>
                          Edit
                        </Button>
                        <Button size="sm" variant="destructive" onClick={() => setDeleteTarget(symptom)}>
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
            {isEditing ? `Editing ${formState.id}` : "Create a new symptom"}
          </p>
          <h3 className="text-[20px] font-semibold text-[hsl(var(--text-primary))]">Symptom Details</h3>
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
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Baseline Priority</label>
            <Input
              type="number"
              min={0}
              value={formState.baseline_priority ?? ""}
              onChange={(event) => {
                const value = event.target.value;
                const parsed = value === "" ? undefined : Number(value);
                setFormState((prev) => ({
                  ...prev,
                  baseline_priority: Number.isNaN(parsed) ? undefined : parsed,
                }));
              }}
            />
          </div>
        </div>

        <div>
          <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Overview *</label>
          <Textarea
            value={formState.overview}
            onChange={(event) => setFormState((prev) => ({ ...prev, overview: event.target.value }))}
            className="min-h-[140px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px]"
            aria-invalid={Boolean(errors.overview)}
          />
          {errors.overview && <p className="text-xs text-[hsl(var(--danger))] mt-1">{errors.overview}</p>}
        </div>

        {isEditing && selectedSymptom && (
          <ContentEditorCallout
            label="Detailed symptom content"
            hasContent={Boolean(selectedSymptom.content_html || selectedSymptom.content_text)}
            onWrite={() => navigate(`/content/symptoms/${selectedSymptom.id}`)}
          />
        )}

        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Patient Phrases</label>
            <Textarea
              value={phrasesText}
              onChange={(event) => setPhrasesText(event.target.value)}
              placeholder="Add one phrase per line"
              className="min-h-[120px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px]"
            />
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Synonyms</label>
            <Textarea
              value={synonymsText}
              onChange={(event) => setSynonymsText(event.target.value)}
              placeholder="Add one synonym per line"
              className="min-h-[120px] bg-[hsl(var(--surface-600))] border-[hsl(var(--stroke-100))] rounded-[12px]"
            />
          </div>
        </div>

        {/* Linked Products Section */}
        <div
          className={`space-y-4 ${
            errors.linked_products ? "rounded-[12px] border border-[hsl(var(--danger))] p-3" : ""
          }`}
        >
          <div className="flex items-center justify-between">
            <div>
              <h4 className="text-[18px] font-semibold text-[hsl(var(--text-primary))]">Linked Products</h4>
              <p className="text-xs text-[hsl(var(--text-tertiary))]">
                Attach products to this symptom and add symptom-specific documentation.
              </p>
            </div>
            <Button variant="outline" size="sm" onClick={addLinkedProduct}>
              <Plus className="w-4 h-4 mr-1" /> Add Product
            </Button>
          </div>

          {errors.linked_products && (
            <p className="text-xs text-[hsl(var(--danger))]">{errors.linked_products}</p>
          )}

          {formState.linked_products.length === 0 ? (
            <p className="text-sm text-[hsl(var(--text-tertiary))] italic">No linked products yet.</p>
          ) : (
            <div className="space-y-4">
              {formState.linked_products.map((link, index) => (
                <div
                  key={`prod-link-${index}`}
                  className="rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] p-4 space-y-3"
                >
                  <div className="grid gap-3 md:grid-cols-2">
                    <div className="md:col-span-2">
                      <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Product *</label>
                      <Select
                        value={link.product_id || "none"}
                        onValueChange={(value) =>
                          updateLinkedProduct(index, { product_id: value === "none" ? "" : value })
                        }
                      >
                        <SelectTrigger
                          className="h-9"
                          aria-invalid={Boolean(errors.linked_products) && !link.product_id}
                        >
                          <SelectValue placeholder="Select product" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="none">Select product</SelectItem>
                          {products.map((product) => (
                            <SelectItem key={product.id} value={product.id}>
                              {product.name}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    <div>
                      <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Priority</label>
                      <Input
                        type="number"
                        min={1}
                        value={link.priority ?? ""}
                        onChange={(event) => {
                          const value = event.target.value;
                          const parsed = value === "" ? undefined : Number(value);
                          updateLinkedProduct(index, { priority: Number.isNaN(parsed) ? undefined : parsed });
                        }}
                      />
                    </div>
                    <div className="md:col-span-2">
                      <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Notes</label>
                      <Textarea
                        value={link.notes ?? ""}
                        onChange={(event) => updateLinkedProduct(index, { notes: event.target.value })}
                        placeholder="Optional notes for this link"
                        className="min-h-[80px]"
                      />
                    </div>
                  </div>

                  <div className="flex items-center justify-between">
                    <Button
                      variant="outline"
                      size="sm"
                      className="text-xs h-8"
                      onClick={() => setProductDocIndex(index)}
                      disabled={!link.product_id}
                    >
                      {link.doc_html || (link.ingredient_docs ?? []).some((doc) => doc.doc_html)
                        ? "Edit Doc"
                        : "Add Doc"}
                    </Button>
                    <Button variant="destructive" size="sm" onClick={() => removeLinkedProduct(index)}>
                      Remove
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Linked Remedies Section */}
        <div
          className={`space-y-4 ${
            errors.linked_remedies ? "rounded-[12px] border border-[hsl(var(--danger))] p-3" : ""
          }`}
        >
          <div className="flex items-center justify-between">
            <div>
              <h4 className="text-[18px] font-semibold text-[hsl(var(--text-primary))]">Linked Remedies</h4>
              <p className="text-xs text-[hsl(var(--text-tertiary))]">
                Attach remedies to this symptom and add symptom-specific documentation.
              </p>
            </div>
            <Button variant="outline" size="sm" onClick={addLinkedRemedy}>
              <Plus className="w-4 h-4 mr-1" /> Add Remedy
            </Button>
          </div>

          {errors.linked_remedies && (
            <p className="text-xs text-[hsl(var(--danger))]">{errors.linked_remedies}</p>
          )}

          {formState.linked_remedies.length === 0 ? (
            <p className="text-sm text-[hsl(var(--text-tertiary))] italic">No linked remedies yet.</p>
          ) : (
            <div className="space-y-4">
              {formState.linked_remedies.map((link, index) => (
                <div
                  key={`remedy-link-${index}`}
                  className="rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] p-4 space-y-3"
                >
                  <div className="grid gap-3 md:grid-cols-2">
                    <div className="md:col-span-2">
                      <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Remedy *</label>
                      <Select
                        value={link.remedy_id || "none"}
                        onValueChange={(value) =>
                          updateLinkedRemedy(index, { remedy_id: value === "none" ? "" : value })
                        }
                      >
                        <SelectTrigger
                          className="h-9"
                          aria-invalid={Boolean(errors.linked_remedies) && !link.remedy_id}
                        >
                          <SelectValue placeholder="Select remedy" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="none">Select remedy</SelectItem>
                          {remedies.map((remedy) => (
                            <SelectItem key={remedy.id} value={remedy.id}>
                              {remedy.name}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    <div>
                      <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Priority</label>
                      <Input
                        type="number"
                        min={1}
                        value={link.priority ?? ""}
                        onChange={(event) => {
                          const value = event.target.value;
                          const parsed = value === "" ? undefined : Number(value);
                          updateLinkedRemedy(index, { priority: Number.isNaN(parsed) ? undefined : parsed });
                        }}
                      />
                    </div>
                    <div className="md:col-span-2">
                      <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Notes</label>
                      <Textarea
                        value={link.notes ?? ""}
                        onChange={(event) => updateLinkedRemedy(index, { notes: event.target.value })}
                        placeholder="Optional notes for this link"
                        className="min-h-[80px]"
                      />
                    </div>
                  </div>

                  <div className="flex items-center justify-between">
                    <Button
                      variant="outline"
                      size="sm"
                      className="text-xs h-8"
                      onClick={() => setRemedyDocIndex(index)}
                      disabled={!link.remedy_id}
                    >
                      {link.doc_html ? "Edit Doc" : "Add Doc"}
                    </Button>
                    <Button variant="destructive" size="sm" onClick={() => removeLinkedRemedy(index)}>
                      Remove
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Foods to Include Section */}
        <div className="space-y-4">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h4 className="text-[18px] font-semibold text-[hsl(var(--text-primary))]">Foods to Include</h4>
              <p className="text-xs text-[hsl(var(--text-tertiary))]">
                Foods that are beneficial for this symptom.
              </p>
            </div>
            <Button variant="outline" onClick={addFoodToInclude} disabled={foods.length === 0}>
              + Add Food
            </Button>
          </div>

          {formState.foods_to_include.length === 0 ? (
            <p className="text-sm text-[hsl(var(--text-tertiary))]">
              {foods.length === 0 ? "No foods available. Create foods first." : "No foods to include added yet."}
            </p>
          ) : (
            <div className="space-y-3">
              {formState.foods_to_include.map((link, index) => (
                <div
                  key={`include-${index}`}
                  className="grid gap-3 rounded-[16px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] p-4 md:grid-cols-4"
                >
                  <div className="md:col-span-1">
                    <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Food</label>
                    <Select
                      value={link.food_id || undefined}
                      onValueChange={(value) => updateFoodToInclude(index, { food_id: value })}
                    >
                      <SelectTrigger className="h-11 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                        <SelectValue placeholder="Select food" />
                      </SelectTrigger>
                      <SelectContent>
                        {foods.map((food) => (
                          <SelectItem key={food.id} value={food.id}>
                            {food.name}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="md:col-span-2">
                    <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Reason</label>
                    <Input
                      value={link.reason ?? ""}
                      onChange={(event) => updateFoodToInclude(index, { reason: event.target.value })}
                      placeholder="Why this food is beneficial"
                    />
                  </div>
                  <div className="flex items-end justify-end gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      className="text-xs"
                      onClick={() => setFoodDocTarget({ type: "include", index })}
                    >
                      {link.doc_html ? "Edit Doc" : "Add Doc"}
                    </Button>
                    <Button variant="outline" onClick={() => removeFoodToInclude(index)}>
                      Remove
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Foods to Avoid Section */}
        <div className="space-y-4">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h4 className="text-[18px] font-semibold text-[hsl(var(--text-primary))]">Foods to Avoid</h4>
              <p className="text-xs text-[hsl(var(--text-tertiary))]">
                Foods that may worsen this symptom.
              </p>
            </div>
            <Button variant="outline" onClick={addFoodToAvoid} disabled={foods.length === 0}>
              + Add Food
            </Button>
          </div>

          {formState.foods_to_avoid.length === 0 ? (
            <p className="text-sm text-[hsl(var(--text-tertiary))]">
              {foods.length === 0 ? "No foods available. Create foods first." : "No foods to avoid added yet."}
            </p>
          ) : (
            <div className="space-y-3">
              {formState.foods_to_avoid.map((link, index) => (
                <div
                  key={`avoid-${index}`}
                  className="grid gap-3 rounded-[16px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] p-4 md:grid-cols-4"
                >
                  <div className="md:col-span-1">
                    <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Food</label>
                    <Select
                      value={link.food_id || undefined}
                      onValueChange={(value) => updateFoodToAvoid(index, { food_id: value })}
                    >
                      <SelectTrigger className="h-11 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                        <SelectValue placeholder="Select food" />
                      </SelectTrigger>
                      <SelectContent>
                        {foods.map((food) => (
                          <SelectItem key={food.id} value={food.id}>
                            {food.name}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="md:col-span-2">
                    <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Reason</label>
                    <Input
                      value={link.reason ?? ""}
                      onChange={(event) => updateFoodToAvoid(index, { reason: event.target.value })}
                      placeholder="Why this food should be avoided"
                    />
                  </div>
                  <div className="flex items-end justify-end gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      className="text-xs"
                      onClick={() => setFoodDocTarget({ type: "avoid", index })}
                    >
                      {link.doc_html ? "Edit Doc" : "Add Doc"}
                    </Button>
                    <Button variant="outline" onClick={() => removeFoodToAvoid(index)}>
                      Remove
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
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

      {productDocIndex !== null && formState.linked_products[productDocIndex] && (
        <ProductSymptomDocDialog
          open
          symptomName={formState.name || "this symptom"}
          product={products.find((p) => p.id === formState.linked_products[productDocIndex].product_id)}
          initialDocHtml={formState.linked_products[productDocIndex].doc_html ?? ""}
          initialIngredientDocs={formState.linked_products[productDocIndex].ingredient_docs ?? []}
          initialDosage={formState.linked_products[productDocIndex].dosage ?? ""}
          onSave={(docHtml, docText, ingredientDocs, dosage) => {
            updateLinkedProduct(productDocIndex, {
              doc_html: docHtml,
              doc_text: docText,
              ingredient_docs: ingredientDocs,
              dosage: dosage || undefined,
            });
            setProductDocIndex(null);
          }}
          onClose={() => setProductDocIndex(null)}
        />
      )}

      {remedyDocIndex !== null && formState.linked_remedies[remedyDocIndex] && (
        <RemedySymptomDocDialog
          open
          symptomName={formState.name || "this symptom"}
          remedy={remedies.find((r) => r.id === formState.linked_remedies[remedyDocIndex].remedy_id)}
          initialDocHtml={formState.linked_remedies[remedyDocIndex].doc_html ?? ""}
          onSave={(docHtml, docText) => {
            updateLinkedRemedy(remedyDocIndex, {
              doc_html: docHtml,
              doc_text: docText,
            });
            setRemedyDocIndex(null);
          }}
          onClose={() => setRemedyDocIndex(null)}
        />
      )}

      {foodDocTarget && (() => {
        const foodList = foodDocTarget.type === "include" ? formState.foods_to_include : formState.foods_to_avoid;
        const foodLink = foodList[foodDocTarget.index];
        if (!foodLink) return null;
        return (
          <FoodDocDialog
            open
            foodName={foodMap.get(foodLink.food_id) ?? foodLink.food_id}
            relationshipType={foodDocTarget.type}
            symptomName={formState.name}
            initialHtml={foodLink.doc_html ?? ""}
            onSave={(html, text) => {
              const updater = foodDocTarget.type === "include" ? updateFoodToInclude : updateFoodToAvoid;
              updater(foodDocTarget.index, { doc_html: html, doc_text: text });
              setFoodDocTarget(null);
            }}
            onClose={() => setFoodDocTarget(null)}
          />
        );
      })()}

      <AlertDialog
        open={Boolean(deleteTarget)}
        onOpenChange={(open) => {
          if (!open) setDeleteTarget(null);
        }}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete symptom</AlertDialogTitle>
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

export default SymptomsPage;
