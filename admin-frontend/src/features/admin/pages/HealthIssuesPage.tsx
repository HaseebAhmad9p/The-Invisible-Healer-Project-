import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { EditorContent, useEditor } from "@tiptap/react";
import { TIPTAP_EXTENSIONS, stripHtml, MiniToolbar, IngredientEditor } from "../components/TipTapUtils";
import AdminShell from "@/layouts/AdminShell";
import MultiSelect from "../components/MultiSelect";
import ContentEditorCallout from "../components/ContentEditorCallout";
import { adminApi } from "../api/adminApi";
import { generateHealthIssueId } from "../utils/idGenerator";
import { getErrorMessage } from "../utils/errorMessage";
import type {
  BaselineProductDoc,
  BaselineRemedyDoc,
  Category,
  DiseaseSymptomLinkInput,
  EmbeddedQuestion,
  Food,
  QuestionType,
  QuestionFlowDecision,
  QuestionProductDecision,
  HealthIssue,
  HealthIssuePayload,
  HealthIssueFoodLinkInput,
  HealthIssueStatus,
  IngredientDoc,
  Product,
  ProductIngredientDocs,
  RedFlag,
  Remedy,
  SeverityClass,
  SymptomRemedyDoc,
  Symptom,
  Typicality,
  FoodRelationshipType,
} from "../types";
import { Button } from "@/shared/components/ui/button";
import { Input } from "@/shared/components/ui/input";
import { Textarea } from "@/shared/components/ui/textarea";
import { toast } from "@/shared/components/ui/sonner";
import { Switch } from "@/shared/components/ui/switch";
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
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/shared/components/ui/dialog";
import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from "@/shared/components/ui/tabs";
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
import { Trash2 } from "lucide-react";

const severityOptions: SeverityClass[] = ["mild", "moderate", "severe", "critical"];
const statusOptions: HealthIssueStatus[] = ["draft", "published", "deprecated"];
const typicalOptions: Typicality[] = ["common", "less_common"];
const QUESTION_TYPES: { value: QuestionType; label: string }[] = [
  { value: "yes_no", label: "Yes/No" },
  { value: "single_choice", label: "Single Choice" },
  { value: "multi_choice", label: "Multi Choice" },
  { value: "scale_1_5", label: "Scale 1-5" },
  { value: "scale_1_10", label: "Scale 1-10" },
  { value: "duration", label: "Duration" },
  { value: "numeric", label: "Numeric" },
  { value: "free_text", label: "Free Text" },
];

const parseQuestionOptions = (value: string) =>
  value
    .split(/[\n,]+/)
    .map((item) => item.trim())
    .filter(Boolean);

const normalizeQuestionProductDecisions = (
  products?: QuestionProductDecision[],
): QuestionProductDecision[] => {
  if (!Array.isArray(products)) return [];
  return products
    .map((product) => ({
      product_id: String(product.product_id ?? "").trim(),
      dosage: String(product.dosage ?? "").trim() || undefined,
      reason: String(product.reason ?? "").trim() || undefined,
    }))
    .filter((product) => product.product_id);
};

const normalizeQuestionFlowDecision = (
  decision?: QuestionFlowDecision,
): QuestionFlowDecision | undefined => {
  if (!decision) return undefined;

  const products = normalizeQuestionProductDecisions(decision.products);
  const askNext = decision.ask_next === false ? false : undefined;
  const stopQuestions = decision.stop_questions ? true : undefined;
  const nextQuestionId = String(decision.next_question_id ?? "").trim() || undefined;

  if (!products.length && askNext === undefined && !stopQuestions && !nextQuestionId) {
    return undefined;
  }

  return {
    products: products.length ? products : undefined,
    ask_next: askNext,
    stop_questions: stopQuestions,
    next_question_id: nextQuestionId,
  };
};

const createEmptyQuestion = (index: number): EmbeddedQuestion => ({
  id: `q${index + 1}`,
  text: "",
  type: "yes_no",
  options: [],
  required: true,
  order: index + 1,
});

const normalizeQuestions = (questions: EmbeddedQuestion[]): EmbeddedQuestion[] =>
  questions.map((question, index) => ({
    ...question,
    id: `q${index + 1}`,
    order: index + 1,
    on_yes: normalizeQuestionFlowDecision(question.on_yes),
    on_no: normalizeQuestionFlowDecision(question.on_no),
  }));

const uniqueValues = (items: string[]): string[] => Array.from(new Set(items.filter(Boolean)));

const createRelatedSymptom = (): DiseaseSymptomLinkInput => ({
  symptom_id: "",
  weight: 0.5,
  is_hallmark: false,
  typical: "common",
  questions: [],
  doc_ingredient_chunks: [],
  doc_remedy_chunks: [],
});

// Extend the FormErrors type to allow dynamic question errors
type FormErrors = Partial<Record<keyof HealthIssuePayload | string, string>>;

const FIELD_LABELS: Record<string, string> = {
  name: "Name",
  category_id: "Category",
  overview: "Overview",
  related_symptoms: "Related Symptoms",
  foods_to_include: "Foods to Include",
  foods_to_avoid: "Foods to Avoid",
};

type HealthIssueFormState = {
  id: string;
  name: string;
  category_id: string;
  category_doc_html?: string;
  category_doc_text?: string;
  why_do_i_have_html?: string;
  why_do_i_have_text?: string;
  overview: string;
  content_html?: string;
  content_text?: string;
  content_json?: Record<string, unknown>;
  aliases: string[];
  severity_class?: SeverityClass;
  red_flag_ids: string[];
  baseline_product_ids: string[];
  baseline_remedy_ids: string[];
  baseline_product_docs: BaselineProductDoc[];
  baseline_remedy_docs: BaselineRemedyDoc[];
  status: HealthIssueStatus;
  questions: EmbeddedQuestion[];
  related_symptoms: DiseaseSymptomLinkInput[];
  foods_to_include: HealthIssueFoodLinkInput[];
  foods_to_avoid: HealthIssueFoodLinkInput[];
};

const createEmptyForm = (): HealthIssueFormState => ({
  id: "",
  name: "",
  category_id: "",
  category_doc_html: "",
  category_doc_text: "",
  why_do_i_have_html: "",
  why_do_i_have_text: "",
  overview: "",
  content_html: "",
  content_text: "",
  content_json: undefined,
  aliases: [],
  severity_class: undefined,
  red_flag_ids: [],
  baseline_product_ids: [],
  baseline_remedy_ids: [],
  baseline_product_docs: [],
  baseline_remedy_docs: [],
  status: "draft",
  questions: [],
  related_symptoms: [],
  foods_to_include: [],
  foods_to_avoid: [],
});

const createFoodLink = (): HealthIssueFoodLinkInput => ({
  food_id: "",
  relationship_type: "include",
  priority: 5,
  reason: "",
});

/** Dialog for editing health issue top-level questions */
const HealthIssueQuestionsDialog = ({
  open,
  healthIssueName,
  initialQuestions,
  products,
  onSave,
  onClose,
}: {
  open: boolean;
  healthIssueName: string;
  initialQuestions: EmbeddedQuestion[];
  products: Product[];
  onSave: (questions: EmbeddedQuestion[]) => void;
  onClose: () => void;
}) => {
  type BranchKey = "on_yes" | "on_no";

  const [questions, setQuestions] = useState<EmbeddedQuestion[]>(normalizeQuestions(initialQuestions));

  useEffect(() => {
    setQuestions(normalizeQuestions(initialQuestions));
  }, [open, initialQuestions]);

  const addQuestion = () => {
    setQuestions((prev) => [...prev, createEmptyQuestion(prev.length)]);
  };

  const updateQuestion = (index: number, patch: Partial<EmbeddedQuestion>) => {
    setQuestions((prev) => prev.map((item, idx) => (idx === index ? { ...item, ...patch } : item)));
  };

  const removeQuestion = (index: number) => {
    setQuestions((prev) => normalizeQuestions(prev.filter((_, idx) => idx !== index)));
  };

  const updateBranch = (index: number, branchKey: BranchKey, patch: Partial<QuestionFlowDecision>) => {
    setQuestions((prev) =>
      prev.map((item, idx) => {
        if (idx !== index) return item;
        const current = item[branchKey] ?? {};
        const nextBranch: QuestionFlowDecision = { ...current, ...patch };
        return { ...item, [branchKey]: nextBranch };
      }),
    );
  };

  const addBranchProduct = (index: number, branchKey: BranchKey) => {
    setQuestions((prev) =>
      prev.map((item, idx) => {
        if (idx !== index) return item;
        const current = item[branchKey] ?? {};
        const nextProducts = [
          ...(current.products ?? []),
          { product_id: "", dosage: "", reason: "" } satisfies QuestionProductDecision,
        ];
        return { ...item, [branchKey]: { ...current, products: nextProducts } };
      }),
    );
  };

  const updateBranchProduct = (
    index: number,
    branchKey: BranchKey,
    productIndex: number,
    patch: Partial<QuestionProductDecision>,
  ) => {
    setQuestions((prev) =>
      prev.map((item, idx) => {
        if (idx !== index) return item;
        const current = item[branchKey] ?? {};
        const nextProducts = (current.products ?? []).map((product, pIdx) =>
          pIdx === productIndex ? { ...product, ...patch } : product,
        );
        return { ...item, [branchKey]: { ...current, products: nextProducts } };
      }),
    );
  };

  const removeBranchProduct = (index: number, branchKey: BranchKey, productIndex: number) => {
    setQuestions((prev) =>
      prev.map((item, idx) => {
        if (idx !== index) return item;
        const current = item[branchKey] ?? {};
        const nextProducts = (current.products ?? []).filter((_, pIdx) => pIdx !== productIndex);
        return { ...item, [branchKey]: { ...current, products: nextProducts } };
      }),
    );
  };

  const handleSave = () => {
    onSave(normalizeQuestions(questions));
  };

  return (
    <Dialog open={open} onOpenChange={(isOpen) => { if (!isOpen) onClose(); }}>
      <DialogContent className="max-w-3xl max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Health Issue Questions — {healthIssueName}</DialogTitle>
          <DialogDescription>
            These questions will be asked when users select this health issue. They help gather specific information about the condition.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <p className="text-sm text-[hsl(var(--text-secondary))]">
              Configure intake questions for this health issue.
            </p>
            <Button variant="outline" size="sm" onClick={addQuestion}>
              + Add Question
            </Button>
          </div>

          {questions.length === 0 ? (
            <p className="text-sm text-[hsl(var(--text-tertiary))]">
              No questions configured for this health issue.
            </p>
          ) : (
            <div className="space-y-3">
              {questions.map((question, index) => (
                <div
                  key={`${question.id}-${index}`}
                  className="rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] p-3 space-y-3"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium text-[hsl(var(--text-primary))]">
                      Question {index + 1}
                    </span>
                    <Button variant="outline" size="sm" onClick={() => removeQuestion(index)}>
                      Remove
                    </Button>
                  </div>

                  <div className="grid gap-3 md:grid-cols-2">
                    <div className="md:col-span-2">
                      <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Question Text *</label>
                      <Input
                        value={question.text}
                        onChange={(event) => updateQuestion(index, { text: event.target.value })}
                        placeholder="Enter the question"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Type</label>
                      <Select
                        value={question.type}
                        onValueChange={(value: QuestionType) => updateQuestion(index, { type: value })}
                      >
                        <SelectTrigger className="h-10 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          {QUESTION_TYPES.map((type) => (
                            <SelectItem key={type.value} value={type.value}>
                              {type.label}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    <div>
                      <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Help Text</label>
                      <Input
                        value={question.help_text || ""}
                        onChange={(event) => updateQuestion(index, { help_text: event.target.value || undefined })}
                        placeholder="Optional help text"
                      />
                    </div>

                    {(question.type === "single_choice" || question.type === "multi_choice") && (
                      <div className="md:col-span-2">
                        <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">
                          Options (one per line)
                        </label>
                        <Textarea
                          value={(question.options || []).join("\n")}
                          onChange={(event) =>
                            updateQuestion(index, { options: parseQuestionOptions(event.target.value) })
                          }
                          className="min-h-[90px]"
                          placeholder="Option 1&#10;Option 2"
                        />
                      </div>
                    )}

                    {(question.type === "duration" || question.type === "numeric") && (
                      <div>
                        <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Units</label>
                        <Input
                          value={question.units || ""}
                          onChange={(event) => updateQuestion(index, { units: event.target.value || undefined })}
                          placeholder="e.g. days, mg"
                        />
                      </div>
                    )}

                    <div className="md:col-span-2 space-y-3">
                      <label className="block text-xs text-[hsl(var(--text-tertiary))]">Yes/No Branch Actions</label>

                      {question.type !== "yes_no" ? (
                        <p className="text-xs text-[hsl(var(--text-tertiary))] rounded-[10px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-600))] p-2">
                          Set question type to <strong>Yes/No</strong> to configure branch actions.
                        </p>
                      ) : (
                        <div className="grid gap-3 md:grid-cols-2">
                          {([
                            { key: "on_yes" as const, label: "When answer is YES" },
                            { key: "on_no" as const, label: "When answer is NO" },
                          ] as const).map(({ key, label }) => {
                            const branch = question[key] ?? {};
                            const branchProducts = branch.products ?? [];
                            return (
                              <div
                                key={`${question.id}-${key}`}
                                className="rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-600))] p-3 space-y-3"
                              >
                                <p className="text-xs font-medium text-[hsl(var(--text-secondary))]">{label}</p>

                                <div className="flex flex-wrap items-center gap-4">
                                  <label className="inline-flex items-center gap-2 text-xs text-[hsl(var(--text-secondary))]">
                                    <Switch
                                      checked={branch.ask_next !== false}
                                      onCheckedChange={(checked) => updateBranch(index, key, { ask_next: checked })}
                                    />
                                    Ask next question
                                  </label>
                                  <label className="inline-flex items-center gap-2 text-xs text-[hsl(var(--text-secondary))]">
                                    <Switch
                                      checked={Boolean(branch.stop_questions)}
                                      onCheckedChange={(checked) => updateBranch(index, key, { stop_questions: checked })}
                                    />
                                    Stop questions
                                  </label>
                                </div>

                                <div>
                                  <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Jump to question ID (optional)</label>
                                  <Input
                                    value={branch.next_question_id || ""}
                                    onChange={(event) =>
                                      updateBranch(index, key, {
                                        next_question_id: event.target.value || undefined,
                                      })
                                    }
                                    placeholder="e.g. q2"
                                  />
                                </div>

                                <div className="space-y-2">
                                  <div className="flex items-center justify-between">
                                    <p className="text-xs text-[hsl(var(--text-tertiary))]">
                                      Products to apply from this answer
                                    </p>
                                    <Button
                                      type="button"
                                      size="sm"
                                      variant="outline"
                                      onClick={() => addBranchProduct(index, key)}
                                    >
                                      + Add Product
                                    </Button>
                                  </div>

                                  {branchProducts.length === 0 ? (
                                    <p className="text-xs text-[hsl(var(--text-tertiary))]">No products added for this branch.</p>
                                  ) : (
                                    <div className="space-y-2">
                                      {branchProducts.map((decision, productIndex) => (
                                        <div
                                          key={`${question.id}-${key}-product-${productIndex}`}
                                          className="rounded-[10px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] p-2 space-y-2"
                                        >
                                          <div className="flex items-center justify-between gap-2">
                                            <div className="flex-1">
                                              <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Product</label>
                                              <Select
                                                value={decision.product_id || "__none"}
                                                onValueChange={(value) =>
                                                  updateBranchProduct(index, key, productIndex, {
                                                    product_id: value === "__none" ? "" : value,
                                                  })
                                                }
                                              >
                                                <SelectTrigger className="h-9 rounded-[10px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                                                  <SelectValue placeholder="Select product" />
                                                </SelectTrigger>
                                                <SelectContent>
                                                  <SelectItem value="__none">Select product</SelectItem>
                                                  {products.map((product) => (
                                                    <SelectItem key={product.id} value={product.id}>
                                                      {product.name}
                                                    </SelectItem>
                                                  ))}
                                                </SelectContent>
                                              </Select>
                                            </div>
                                            <Button
                                              type="button"
                                              size="sm"
                                              variant="outline"
                                              onClick={() => removeBranchProduct(index, key, productIndex)}
                                            >
                                              Remove
                                            </Button>
                                          </div>

                                          <div className="grid gap-2 md:grid-cols-2">
                                            <div>
                                              <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Dosage</label>
                                              <Input
                                                value={decision.dosage || ""}
                                                onChange={(event) =>
                                                  updateBranchProduct(index, key, productIndex, {
                                                    dosage: event.target.value || undefined,
                                                  })
                                                }
                                                placeholder="Optional dosage override"
                                              />
                                            </div>
                                            <div>
                                              <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Reason</label>
                                              <Input
                                                value={decision.reason || ""}
                                                onChange={(event) =>
                                                  updateBranchProduct(index, key, productIndex, {
                                                    reason: event.target.value || undefined,
                                                  })
                                                }
                                                placeholder="Why selected from this answer"
                                              />
                                            </div>
                                          </div>
                                        </div>
                                      ))}
                                    </div>
                                  )}
                                </div>
                              </div>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button onClick={handleSave}>Save Questions</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

/** Dialog for editing relationship documents on a symptom link */
const SymptomDocDialog = ({
  open,
  symptomId,
  symptomName,
  healthIssueName,
  initialHiSym,
  initialIngredientChunks,
  initialRemedyChunks,
  products,
  remedies,
  linkedProductIds,
  linkedRemedyIds,
  onSave,
  onClose,
}: {
  open: boolean;
  symptomId: string;
  symptomName: string;
  healthIssueName: string;
  initialHiSym: string;
  initialIngredientChunks: ProductIngredientDocs[];
  initialRemedyChunks: SymptomRemedyDoc[];
  products: Product[];
  remedies: Remedy[];
  linkedProductIds: Set<string>;
  linkedRemedyIds: Set<string>;
  onSave: (
    hiSymHtml: string,
    hiSymText: string,
    ingredientChunks: ProductIngredientDocs[],
    remedyChunks: SymptomRemedyDoc[],
  ) => void;
  onClose: () => void;
}) => {
  const hiSymEditor = useEditor({
    extensions: TIPTAP_EXTENSIONS,
    content: initialHiSym || "",
  }, [open, initialHiSym]);

  const [ingredientChunks, setIngredientChunks] = useState<ProductIngredientDocs[]>(
    initialIngredientChunks,
  );
  const [remedyChunks, setRemedyChunks] = useState<SymptomRemedyDoc[]>(initialRemedyChunks);
  const [addingProduct, setAddingProduct] = useState(false);
  const [addingRemedy, setAddingRemedy] = useState(false);

  // Reset local state when dialog opens with new data
  useEffect(() => {
    setIngredientChunks(initialIngredientChunks);
    setRemedyChunks(initialRemedyChunks);
    setAddingProduct(false);
    setAddingRemedy(false);
  }, [open, initialIngredientChunks, initialRemedyChunks]);

  const productMap = useMemo(() => new Map(products.map((p) => [p.id, p])), [products]);
  const remedyMap = useMemo(() => new Map(remedies.map((r) => [r.id, r])), [remedies]);

  const addedProductIds = useMemo(
    () => new Set(ingredientChunks.map((c) => c.product_id)),
    [ingredientChunks],
  );

  const availableProducts = useMemo(() => {
    const available = products.filter((p) => !addedProductIds.has(p.id));
    // Sort: linked-to-symptom products first
    return available.sort((a, b) => {
      const aLinked = linkedProductIds.has(a.id) ? 0 : 1;
      const bLinked = linkedProductIds.has(b.id) ? 0 : 1;
      return aLinked - bLinked;
    });
  }, [products, addedProductIds, linkedProductIds]);

  const addedRemedyIds = useMemo(
    () => new Set(remedyChunks.map((c) => c.remedy_id)),
    [remedyChunks],
  );

  const availableRemedies = useMemo(() => {
    const available = remedies.filter((r) => !addedRemedyIds.has(r.id));
    return available.sort((a, b) => {
      const aLinked = linkedRemedyIds.has(a.id) ? 0 : 1;
      const bLinked = linkedRemedyIds.has(b.id) ? 0 : 1;
      return aLinked - bLinked;
    });
  }, [remedies, addedRemedyIds, linkedRemedyIds]);

  const handleAddProduct = (productId: string) => {
    const product = productMap.get(productId);
    if (!product) return;
    const ingredients: IngredientDoc[] = product.formulation.map((f) => ({
      ingredient: f.ingredient,
      amount: f.amount,
    }));
    setIngredientChunks((prev) => [...prev, { product_id: productId, dosage: "", ingredients }]);
    setAddingProduct(false);
  };

  const handleRemoveProduct = (productId: string) => {
    setIngredientChunks((prev) => prev.filter((c) => c.product_id !== productId));
  };

  const handleChunkDosageUpdate = (productId: string, dosage: string) => {
    setIngredientChunks((prev) =>
      prev.map((chunk) =>
        chunk.product_id !== productId ? chunk : { ...chunk, dosage },
      ),
    );
  };

  const handleIngredientUpdate = (
    productId: string,
    ingredientName: string,
    html: string,
    text: string,
  ) => {
    setIngredientChunks((prev) =>
      prev.map((chunk) =>
        chunk.product_id !== productId
          ? chunk
          : {
              ...chunk,
              ingredients: chunk.ingredients.map((ing) =>
                ing.ingredient !== ingredientName
                  ? ing
                  : { ...ing, doc_html: html, doc_text: text },
              ),
            },
      ),
    );
  };

  const handleAddRemedy = (remedyId: string) => {
    if (!remedyMap.get(remedyId)) return;
    setRemedyChunks((prev) => [...prev, { remedy_id: remedyId, doc_html: "", doc_text: "" }]);
    setAddingRemedy(false);
  };

  const handleRemoveRemedy = (remedyId: string) => {
    setRemedyChunks((prev) => prev.filter((c) => c.remedy_id !== remedyId));
  };

  const handleRemedyUpdate = (remedyId: string, html: string, text: string) => {
    setRemedyChunks((prev) =>
      prev.map((chunk) => (chunk.remedy_id !== remedyId ? chunk : { ...chunk, doc_html: html, doc_text: text })),
    );
  };

  const handleSave = useCallback(() => {
    const hiSymHtml = hiSymEditor?.getHTML() ?? "";
    const hiSymText = stripHtml(hiSymHtml);
    onSave(hiSymHtml, hiSymText, ingredientChunks, remedyChunks);
  }, [hiSymEditor, ingredientChunks, remedyChunks, onSave]);

  return (
    <Dialog open={open} onOpenChange={(isOpen) => { if (!isOpen) onClose(); }}>
      <DialogContent className="max-w-3xl max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Add Document — {symptomName}</DialogTitle>
          <DialogDescription>
            Attach detailed documentation for this symptom's relationship with <strong>{healthIssueName}</strong>.
          </DialogDescription>
        </DialogHeader>

        <Tabs defaultValue="hi_sym" className="w-full">
          <TabsList className="grid w-full grid-cols-3">
            <TabsTrigger value="hi_sym">HI ↔ Symptom</TabsTrigger>
            <TabsTrigger value="hi_sym_prod">HI → Sym ↔ Product</TabsTrigger>
            <TabsTrigger value="hi_sym_rem">HI → Sym ↔ Remedy</TabsTrigger>
          </TabsList>

          <TabsContent value="hi_sym" className="mt-4 space-y-2">
            <p className="text-sm text-[hsl(var(--text-secondary))]">
              Describe how <strong>{symptomName}</strong> relates to <strong>{healthIssueName}</strong>.
            </p>
            <div className="rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] overflow-hidden">
              <MiniToolbar editor={hiSymEditor} />
              <EditorContent editor={hiSymEditor} className="prose prose-sm max-w-none p-3 min-h-[180px] focus-within:outline-none [&_.tiptap]:outline-none [&_.tiptap]:min-h-[160px]" />
            </div>
          </TabsContent>

          <TabsContent value="hi_sym_prod" className="mt-4 space-y-3">
            <div className="flex items-center justify-between">
              <p className="text-sm text-[hsl(var(--text-secondary))]">
                Per-ingredient docs for products treating <strong>{symptomName}</strong> in the context of <strong>{healthIssueName}</strong>.
              </p>
              {!addingProduct && availableProducts.length > 0 && (
                <Button variant="outline" size="sm" onClick={() => setAddingProduct(true)}>
                  + Add Product
                </Button>
              )}
            </div>

            {addingProduct && (
              <div className="flex items-center gap-2">
                <Select onValueChange={(val) => handleAddProduct(val)}>
                  <SelectTrigger className="h-10 flex-1 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                    <SelectValue placeholder="Select a product" />
                  </SelectTrigger>
                  <SelectContent>
                    {availableProducts.map((p) => (
                      <SelectItem key={p.id} value={p.id}>
                        {p.name} {p.brand ? `(${p.brand})` : ""} — {p.formulation.length} ingredient{p.formulation.length !== 1 ? "s" : ""}
                        {linkedProductIds.has(p.id) && (
                          <span className="ml-1 text-xs text-[hsl(var(--success))]">(linked to symptom)</span>
                        )}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <Button variant="outline" size="sm" onClick={() => setAddingProduct(false)}>
                  Cancel
                </Button>
              </div>
            )}

            {ingredientChunks.length === 0 && !addingProduct && (
              <p className="text-sm text-[hsl(var(--text-tertiary))]">
                No products added yet. Click "Add Product" to select a product and document its ingredients.
              </p>
            )}

            {ingredientChunks.map((chunk) => {
              const product = productMap.get(chunk.product_id);
              return (
                <div key={chunk.product_id} className="space-y-2">
                  <div className="flex items-center justify-between">
                    <h4 className="text-sm font-semibold text-[hsl(var(--text-primary))]">
                      {product?.name ?? chunk.product_id}
                      {product?.brand && (
                        <span className="text-xs font-normal text-[hsl(var(--text-tertiary))] ml-1">
                          ({product.brand})
                        </span>
                      )}
                    </h4>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleRemoveProduct(chunk.product_id)}
                    >
                      <Trash2 className="h-3.5 w-3.5 mr-1" />
                      Remove
                    </Button>
                  </div>

                  <div className="mb-2">
                    <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Dosage (for this symptom context)</label>
                    <Input
                      placeholder="e.g. 2 capsules daily for 6 weeks"
                      value={chunk.dosage ?? ""}
                      onChange={(e) => handleChunkDosageUpdate(chunk.product_id, e.target.value)}
                      className="max-w-md"
                    />
                  </div>

                  <div className="space-y-2 pl-2 border-l-2 border-[hsl(var(--stroke-200))]">
                    {chunk.ingredients.map((ing) => (
                      <IngredientEditor
                        key={`${chunk.product_id}-${ing.ingredient}`}
                        ingredient={ing.ingredient}
                        amount={ing.amount}
                        initialHtml={ing.doc_html ?? ""}
                        onUpdate={(html, text) =>
                          handleIngredientUpdate(chunk.product_id, ing.ingredient, html, text)
                        }
                      />
                    ))}
                    {chunk.ingredients.length === 0 && (
                      <p className="text-xs text-[hsl(var(--text-tertiary))] py-2">
                        This product has no ingredients in its formulation.
                      </p>
                    )}
                  </div>
                </div>
              );
            })}
          </TabsContent>

          <TabsContent value="hi_sym_rem" className="mt-4 space-y-3">
            <div className="flex items-center justify-between">
              <p className="text-sm text-[hsl(var(--text-secondary))]">
                Remedy docs for treatments linked to <strong>{symptomName}</strong> in the context of <strong>{healthIssueName}</strong>.
              </p>
              {!addingRemedy && availableRemedies.length > 0 && (
                <Button variant="outline" size="sm" onClick={() => setAddingRemedy(true)}>
                  + Add Remedy
                </Button>
              )}
            </div>

            {addingRemedy && (
              <div className="flex items-center gap-2">
                <Select onValueChange={(val) => handleAddRemedy(val)}>
                  <SelectTrigger className="h-10 flex-1 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                    <SelectValue placeholder="Select a remedy" />
                  </SelectTrigger>
                  <SelectContent>
                    {availableRemedies.map((r) => (
                      <SelectItem key={r.id} value={r.id}>
                        {r.name}
                        {linkedRemedyIds.has(r.id) && (
                          <span className="ml-1 text-xs text-[hsl(var(--success))]">(linked to symptom)</span>
                        )}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <Button variant="outline" size="sm" onClick={() => setAddingRemedy(false)}>
                  Cancel
                </Button>
              </div>
            )}

            {remedyChunks.length === 0 && !addingRemedy && (
              <p className="text-sm text-[hsl(var(--text-tertiary))]">
                No remedies added yet. Click "Add Remedy" to document symptom-level remedy continuation.
              </p>
            )}

            <div className="space-y-2 pl-2 border-l-2 border-[hsl(var(--stroke-200))]">
              {remedyChunks.map((chunk) => {
                const remedy = remedyMap.get(chunk.remedy_id);
                return (
                  <div key={chunk.remedy_id} className="space-y-2">
                    <div className="flex items-center justify-between">
                      <h4 className="text-sm font-semibold text-[hsl(var(--text-primary))]">
                        {remedy?.name ?? chunk.remedy_id}
                      </h4>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => handleRemoveRemedy(chunk.remedy_id)}
                      >
                        <Trash2 className="h-3.5 w-3.5 mr-1" />
                        Remove
                      </Button>
                    </div>
                    <IngredientEditor
                      ingredient={remedy?.name ?? chunk.remedy_id}
                      amount=""
                      initialHtml={chunk.doc_html ?? ""}
                      onUpdate={(html, text) => handleRemedyUpdate(chunk.remedy_id, html, text)}
                    />
                  </div>
                );
              })}
            </div>
          </TabsContent>
        </Tabs>

        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button onClick={handleSave}>Save Documents</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

const SymptomQuestionsDialog = ({
  open,
  symptomName,
  healthIssueName,
  initialQuestions,
  products,
  onSave,
  onClose,
}: {
  open: boolean;
  symptomName: string;
  healthIssueName: string;
  initialQuestions: EmbeddedQuestion[];
  products: Product[];
  onSave: (questions: EmbeddedQuestion[]) => void;
  onClose: () => void;
}) => {
  type BranchKey = "on_yes" | "on_no";

  const [questions, setQuestions] = useState<EmbeddedQuestion[]>(normalizeQuestions(initialQuestions));

  useEffect(() => {
    setQuestions(normalizeQuestions(initialQuestions));
  }, [open, initialQuestions]);

  const addQuestion = () => {
    setQuestions((prev) => [...prev, createEmptyQuestion(prev.length)]);
  };

  const updateQuestion = (index: number, patch: Partial<EmbeddedQuestion>) => {
    setQuestions((prev) => prev.map((item, idx) => (idx === index ? { ...item, ...patch } : item)));
  };

  const removeQuestion = (index: number) => {
    setQuestions((prev) => normalizeQuestions(prev.filter((_, idx) => idx !== index)));
  };

  const updateBranch = (index: number, branchKey: BranchKey, patch: Partial<QuestionFlowDecision>) => {
    setQuestions((prev) =>
      prev.map((item, idx) => {
        if (idx !== index) return item;
        const current = item[branchKey] ?? {};
        const nextBranch: QuestionFlowDecision = { ...current, ...patch };
        return { ...item, [branchKey]: nextBranch };
      }),
    );
  };

  const addBranchProduct = (index: number, branchKey: BranchKey) => {
    setQuestions((prev) =>
      prev.map((item, idx) => {
        if (idx !== index) return item;
        const current = item[branchKey] ?? {};
        const nextProducts = [
          ...(current.products ?? []),
          { product_id: "", dosage: "", reason: "" } satisfies QuestionProductDecision,
        ];
        return { ...item, [branchKey]: { ...current, products: nextProducts } };
      }),
    );
  };

  const updateBranchProduct = (
    index: number,
    branchKey: BranchKey,
    productIndex: number,
    patch: Partial<QuestionProductDecision>,
  ) => {
    setQuestions((prev) =>
      prev.map((item, idx) => {
        if (idx !== index) return item;
        const current = item[branchKey] ?? {};
        const nextProducts = (current.products ?? []).map((product, pIdx) =>
          pIdx === productIndex ? { ...product, ...patch } : product,
        );
        return { ...item, [branchKey]: { ...current, products: nextProducts } };
      }),
    );
  };

  const removeBranchProduct = (index: number, branchKey: BranchKey, productIndex: number) => {
    setQuestions((prev) =>
      prev.map((item, idx) => {
        if (idx !== index) return item;
        const current = item[branchKey] ?? {};
        const nextProducts = (current.products ?? []).filter((_, pIdx) => pIdx !== productIndex);
        return { ...item, [branchKey]: { ...current, products: nextProducts } };
      }),
    );
  };

  const handleSave = () => {
    onSave(normalizeQuestions(questions));
  };

  return (
    <Dialog open={open} onOpenChange={(isOpen) => { if (!isOpen) onClose(); }}>
      <DialogContent className="max-w-3xl max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Symptom Questions — {symptomName}</DialogTitle>
          <DialogDescription>
            Questions here are asked only when <strong>{symptomName}</strong> is evaluated under{" "}
            <strong>{healthIssueName || "this health issue"}</strong>.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <p className="text-sm text-[hsl(var(--text-secondary))]">
              Configure intake questions for this health-issue symptom link.
            </p>
            <Button variant="outline" size="sm" onClick={addQuestion}>
              + Add Question
            </Button>
          </div>

          {questions.length === 0 ? (
            <p className="text-sm text-[hsl(var(--text-tertiary))]">
              No questions configured for this symptom link.
            </p>
          ) : (
            <div className="space-y-3">
              {questions.map((question, index) => (
                <div
                  key={`${question.id}-${index}`}
                  className="rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] p-3 space-y-3"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium text-[hsl(var(--text-primary))]">
                      Question {index + 1}
                    </span>
                    <Button variant="outline" size="sm" onClick={() => removeQuestion(index)}>
                      Remove
                    </Button>
                  </div>

                  <div className="grid gap-3 md:grid-cols-2">
                    <div className="md:col-span-2">
                      <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Question Text *</label>
                      <Input
                        value={question.text}
                        onChange={(event) => updateQuestion(index, { text: event.target.value })}
                        placeholder="Enter the question"
                      />
                    </div>
                    <div>
                      <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Type</label>
                      <Select
                        value={question.type}
                        onValueChange={(value: QuestionType) => updateQuestion(index, { type: value })}
                      >
                        <SelectTrigger className="h-10 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          {QUESTION_TYPES.map((type) => (
                            <SelectItem key={type.value} value={type.value}>
                              {type.label}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    <div>
                      <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Help Text</label>
                      <Input
                        value={question.help_text || ""}
                        onChange={(event) => updateQuestion(index, { help_text: event.target.value || undefined })}
                        placeholder="Optional help text"
                      />
                    </div>

                    {(question.type === "single_choice" || question.type === "multi_choice") && (
                      <div className="md:col-span-2">
                        <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">
                          Options (one per line)
                        </label>
                        <Textarea
                          value={(question.options || []).join("\n")}
                          onChange={(event) =>
                            updateQuestion(index, { options: parseQuestionOptions(event.target.value) })
                          }
                          className="min-h-[90px]"
                          placeholder="Option 1&#10;Option 2"
                        />
                      </div>
                    )}

                    {(question.type === "duration" || question.type === "numeric") && (
                      <div>
                        <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Units</label>
                        <Input
                          value={question.units || ""}
                          onChange={(event) => updateQuestion(index, { units: event.target.value || undefined })}
                          placeholder="e.g. days, mg"
                        />
                      </div>
                    )}

                    <div className="md:col-span-2 space-y-3">
                      <label className="block text-xs text-[hsl(var(--text-tertiary))]">Yes/No Branch Actions</label>

                      {question.type !== "yes_no" ? (
                        <p className="text-xs text-[hsl(var(--text-tertiary))] rounded-[10px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-600))] p-2">
                          Set question type to <strong>Yes/No</strong> to configure branch actions.
                        </p>
                      ) : (
                        <div className="grid gap-3 md:grid-cols-2">
                          {([
                            { key: "on_yes" as const, label: "When answer is YES" },
                            { key: "on_no" as const, label: "When answer is NO" },
                          ] as const).map(({ key, label }) => {
                            const branch = question[key] ?? {};
                            const branchProducts = branch.products ?? [];
                            return (
                              <div
                                key={`${question.id}-${key}`}
                                className="rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-600))] p-3 space-y-3"
                              >
                                <p className="text-xs font-medium text-[hsl(var(--text-secondary))]">{label}</p>

                                <div className="flex flex-wrap items-center gap-4">
                                  <label className="inline-flex items-center gap-2 text-xs text-[hsl(var(--text-secondary))]">
                                    <Switch
                                      checked={branch.ask_next !== false}
                                      onCheckedChange={(checked) => updateBranch(index, key, { ask_next: checked })}
                                    />
                                    Ask next question
                                  </label>
                                  <label className="inline-flex items-center gap-2 text-xs text-[hsl(var(--text-secondary))]">
                                    <Switch
                                      checked={Boolean(branch.stop_questions)}
                                      onCheckedChange={(checked) => updateBranch(index, key, { stop_questions: checked })}
                                    />
                                    Stop questions
                                  </label>
                                </div>

                                <div>
                                  <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Jump to question ID (optional)</label>
                                  <Input
                                    value={branch.next_question_id || ""}
                                    onChange={(event) =>
                                      updateBranch(index, key, {
                                        next_question_id: event.target.value || undefined,
                                      })
                                    }
                                    placeholder="e.g. q2"
                                  />
                                </div>

                                <div className="space-y-2">
                                  <div className="flex items-center justify-between">
                                    <p className="text-xs text-[hsl(var(--text-tertiary))]">
                                      Products to apply from this answer
                                    </p>
                                    <Button
                                      type="button"
                                      size="sm"
                                      variant="outline"
                                      onClick={() => addBranchProduct(index, key)}
                                    >
                                      + Add Product
                                    </Button>
                                  </div>

                                  {branchProducts.length === 0 ? (
                                    <p className="text-xs text-[hsl(var(--text-tertiary))]">No products added for this branch.</p>
                                  ) : (
                                    <div className="space-y-2">
                                      {branchProducts.map((decision, productIndex) => (
                                        <div
                                          key={`${question.id}-${key}-product-${productIndex}`}
                                          className="rounded-[10px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] p-2 space-y-2"
                                        >
                                          <div className="flex items-center justify-between gap-2">
                                            <div className="flex-1">
                                              <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Product</label>
                                              <Select
                                                value={decision.product_id || "__none"}
                                                onValueChange={(value) =>
                                                  updateBranchProduct(index, key, productIndex, {
                                                    product_id: value === "__none" ? "" : value,
                                                  })
                                                }
                                              >
                                                <SelectTrigger className="h-9 rounded-[10px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                                                  <SelectValue placeholder="Select product" />
                                                </SelectTrigger>
                                                <SelectContent>
                                                  <SelectItem value="__none">Select product</SelectItem>
                                                  {products.map((product) => (
                                                    <SelectItem key={product.id} value={product.id}>
                                                      {product.name}
                                                    </SelectItem>
                                                  ))}
                                                </SelectContent>
                                              </Select>
                                            </div>
                                            <Button
                                              type="button"
                                              size="sm"
                                              variant="outline"
                                              onClick={() => removeBranchProduct(index, key, productIndex)}
                                            >
                                              Remove
                                            </Button>
                                          </div>

                                          <div className="grid gap-2 md:grid-cols-2">
                                            <div>
                                              <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Dosage</label>
                                              <Input
                                                value={decision.dosage || ""}
                                                onChange={(event) =>
                                                  updateBranchProduct(index, key, productIndex, {
                                                    dosage: event.target.value || undefined,
                                                  })
                                                }
                                                placeholder="Optional dosage override"
                                              />
                                            </div>
                                            <div>
                                              <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Reason</label>
                                              <Input
                                                value={decision.reason || ""}
                                                onChange={(event) =>
                                                  updateBranchProduct(index, key, productIndex, {
                                                    reason: event.target.value || undefined,
                                                  })
                                                }
                                                placeholder="Why selected from this answer"
                                              />
                                            </div>
                                          </div>
                                        </div>
                                      ))}
                                    </div>
                                  )}
                                </div>
                              </div>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button onClick={handleSave}>Save Questions</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};

/** Dialog for editing a baseline product doc (whole-product doc + per-ingredient chunks) */
const BaselineProductDocDialog = ({
  open,
  product,
  initialDoc,
  onSave,
  onClose,
}: {
  open: boolean;
  product: Product | undefined;
  initialDoc: BaselineProductDoc | undefined;
  onSave: (doc: BaselineProductDoc) => void;
  onClose: () => void;
}) => {
  const productName = product?.name ?? "Product";
  const productId = product?.id ?? "";

  const wholeDocEditor = useEditor({
    extensions: TIPTAP_EXTENSIONS,
    content: initialDoc?.doc_html || "",
  }, [open, initialDoc?.doc_html]);

  const [ingredientChunks, setIngredientChunks] = useState<IngredientDoc[]>([]);
  const [dosage, setDosage] = useState(initialDoc?.dosage ?? "");

  useEffect(() => {
    setDosage(initialDoc?.dosage ?? "");
    if (initialDoc?.ingredient_chunks?.length) {
      setIngredientChunks(initialDoc.ingredient_chunks);
    } else if (product) {
      setIngredientChunks(
        product.formulation.map((f) => ({
          ingredient: f.ingredient,
          amount: f.amount,
        })),
      );
    } else {
      setIngredientChunks([]);
    }
  }, [open, initialDoc, product]);

  const handleIngredientUpdate = (ingredientName: string, html: string, text: string) => {
    setIngredientChunks((prev) =>
      prev.map((ing) =>
        ing.ingredient !== ingredientName ? ing : { ...ing, doc_html: html, doc_text: text },
      ),
    );
  };

  const handleSave = useCallback(() => {
    const docHtml = wholeDocEditor?.getHTML() ?? "";
    const docText = stripHtml(docHtml);
    onSave({
      product_id: productId,
      doc_html: docHtml,
      doc_text: docText,
      ingredient_chunks: ingredientChunks,
      dosage: dosage || undefined,
    });
  }, [wholeDocEditor, ingredientChunks, dosage, onSave, productId]);

  return (
    <Dialog open={open} onOpenChange={(isOpen) => { if (!isOpen) onClose(); }}>
      <DialogContent className="max-w-3xl max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Document — {productName}</DialogTitle>
          <DialogDescription>
            Describe how this product helps cure the health issue, then optionally add per-ingredient documentation.
          </DialogDescription>
        </DialogHeader>

        <Tabs defaultValue="whole" className="w-full">
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="whole">Whole Product Doc</TabsTrigger>
            <TabsTrigger value="ingredients">Per-Ingredient Docs</TabsTrigger>
          </TabsList>

          <TabsContent value="whole" className="mt-4 space-y-3">
            <p className="text-sm text-[hsl(var(--text-secondary))]">
              How does <strong>{productName}</strong> help cure this health issue?
            </p>
            <div className="rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] overflow-hidden">
              <MiniToolbar editor={wholeDocEditor} />
              <EditorContent editor={wholeDocEditor} className="prose prose-sm max-w-none p-3 min-h-[180px] focus-within:outline-none [&_.tiptap]:outline-none [&_.tiptap]:min-h-[160px]" />
            </div>
            <div>
              <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Dosage (for this health issue)</label>
              <Input
                placeholder="e.g. 1 capsule twice daily for 4 weeks"
                value={dosage}
                onChange={(e) => setDosage(e.target.value)}
              />
            </div>
          </TabsContent>

          <TabsContent value="ingredients" className="mt-4 space-y-3">
            <p className="text-sm text-[hsl(var(--text-secondary))]">
              Per-ingredient documentation for <strong>{productName}</strong>.
            </p>
            {ingredientChunks.length === 0 && (
              <p className="text-sm text-[hsl(var(--text-tertiary))]">
                This product has no ingredients in its formulation.
              </p>
            )}
            <div className="space-y-2 pl-2 border-l-2 border-[hsl(var(--stroke-200))]">
              {ingredientChunks.map((ing) => (
                <IngredientEditor
                  key={`bp-${productId}-${ing.ingredient}`}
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

/** Dialog for editing a baseline remedy doc (single TipTap editor) */
const BaselineRemedyDocDialog = ({
  open,
  remedyName,
  remedyId,
  initialDoc,
  onSave,
  onClose,
}: {
  open: boolean;
  remedyName: string;
  remedyId: string;
  initialDoc: BaselineRemedyDoc | undefined;
  onSave: (doc: BaselineRemedyDoc) => void;
  onClose: () => void;
}) => {
  const editor = useEditor({
    extensions: TIPTAP_EXTENSIONS,
    content: initialDoc?.doc_html || "",
  }, [open, initialDoc?.doc_html]);

  const handleSave = useCallback(() => {
    const html = editor?.getHTML() ?? "";
    const text = stripHtml(html);
    onSave({ remedy_id: remedyId, doc_html: html, doc_text: text });
  }, [editor, onSave, remedyId]);

  return (
    <Dialog open={open} onOpenChange={(isOpen) => { if (!isOpen) onClose(); }}>
      <DialogContent className="max-w-3xl max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Document — {remedyName}</DialogTitle>
          <DialogDescription>
            Describe how this remedy works for the health issue: how it helps, why it works, when to use it.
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

/** Dialog for editing the category relationship doc */
const CategoryDocDialog = ({
  open,
  categoryName,
  healthIssueName,
  initialHtml,
  onSave,
  onClose,
}: {
  open: boolean;
  categoryName: string;
  healthIssueName: string;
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
          <DialogTitle>Category Relationship Doc</DialogTitle>
          <DialogDescription>
            Describe how <strong>{healthIssueName || "this health issue"}</strong> relates to the <strong>{categoryName}</strong> category.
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

/** Dialog for editing a food link doc */
const FoodDocDialog = ({
  open,
  foodName,
  relationshipType,
  healthIssueName,
  initialHtml,
  onSave,
  onClose,
}: {
  open: boolean;
  foodName: string;
  relationshipType: "include" | "avoid";
  healthIssueName: string;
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
            <strong>{healthIssueName || "this health issue"}</strong>.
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

const HealthIssuesPage = () => {
  const [healthIssues, setHealthIssues] = useState<HealthIssue[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [symptoms, setSymptoms] = useState<Symptom[]>([]);
  const [redFlags, setRedFlags] = useState<RedFlag[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [remedies, setRemedies] = useState<Remedy[]>([]);
  const [foods, setFoods] = useState<Food[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");
  const [formState, setFormState] = useState<HealthIssueFormState>(createEmptyForm());
  const [aliasesText, setAliasesText] = useState("");
  const [errors, setErrors] = useState<FormErrors>({});
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<HealthIssue | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [docDialogIndex, setDocDialogIndex] = useState<number | null>(null);
  const [questionDialogIndex, setQuestionDialogIndex] = useState<number | null>(null);
  const [healthIssueQuestionsOpen, setHealthIssueQuestionsOpen] = useState(false);
  const [symptomTemplateId, setSymptomTemplateId] = useState<string>("none");
  const [baselineProductDocId, setBaselineProductDocId] = useState<string | null>(null);
  const [baselineRemedyDocId, setBaselineRemedyDocId] = useState<string | null>(null);
  const [categoryDocOpen, setCategoryDocOpen] = useState(false);
  const [foodDocTarget, setFoodDocTarget] = useState<{ type: "include" | "avoid"; index: number } | null>(null);
  const navigate = useNavigate();

  const isEditing = Boolean(selectedId);
  const hasSymptoms = symptoms.length > 0;

  const existingIds = useMemo(() => healthIssues.map((issue) => issue.id), [healthIssues]);
  const selectedIssue = useMemo(
    () => healthIssues.find((issue) => issue.id === selectedId) ?? null,
    [healthIssues, selectedId],
  );

  const categoryMap = useMemo(() => {
    return new Map(categories.map((category) => [category.id, category.name]));
  }, [categories]);


  const filteredIssues = useMemo(() => {
    if (!searchTerm.trim()) return healthIssues;
    const query = searchTerm.trim().toLowerCase();
    return healthIssues.filter((issue) =>
      issue.id.toLowerCase().includes(query) || issue.name.toLowerCase().includes(query),
    );
  }, [healthIssues, searchTerm]);

  const visibleErrors = useMemo(
    () =>
      Object.entries(errors).filter(([, message]) => Boolean(message)) as [string, string][],
    [errors],
  );

  const relatedSymptomErrorState = useMemo(() => {
    const missingRows = new Set<number>();
    const symptomRowMap = new Map<string, number[]>();
    formState.related_symptoms.forEach((link, index) => {
      if (!link.symptom_id) {
        missingRows.add(index);
        return;
      }
      const rows = symptomRowMap.get(link.symptom_id) ?? [];
      rows.push(index);
      symptomRowMap.set(link.symptom_id, rows);
    });
    const duplicateRows = new Set<number>();
    symptomRowMap.forEach((rows) => {
      if (rows.length > 1) {
        rows.forEach((row) => duplicateRows.add(row));
      }
    });
    return { missingRows, duplicateRows };
  }, [formState.related_symptoms]);

  useEffect(() => {
    if (isEditing) return;
    const generated = generateHealthIssueId(formState.name, existingIds);
    if (generated !== formState.id) {
      setFormState((prev) => ({ ...prev, id: generated }));
    }
  }, [formState.name, existingIds, isEditing, formState.id]);

  const loadData = async () => {
    setIsLoading(true);
    try {
      const [
        healthIssuesData,
        categoriesData,
        redFlagsData,
        productsData,
        remediesData,
        symptomsData,
        foodsData,
      ] = await Promise.all([
        adminApi.listHealthIssues(),
        adminApi.listCategories(),
        adminApi.listRedFlags(),
        adminApi.listProducts(),
        adminApi.listRemedies(),
        adminApi.listSymptoms(),
        adminApi.listFoods(),
      ]);
      setHealthIssues(healthIssuesData);
      setCategories(categoriesData);
      setRedFlags(redFlagsData);
      setProducts(productsData);
      setRemedies(remediesData);
      setSymptoms(symptomsData);
      setFoods(foodsData);
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to load admin data"));
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const foodMap = useMemo(() => new Map(foods.map((f) => [f.id, f.name])), [foods]);

  const resetForm = () => {
    setFormState(createEmptyForm());
    setAliasesText("");
    setErrors({});
    setSelectedId(null);
    setDocDialogIndex(null);
    setQuestionDialogIndex(null);
    setHealthIssueQuestionsOpen(false);
    setSymptomTemplateId("none");
  };

  const handleEdit = (issue: HealthIssue) => {
    // Create a copy of the issue with questions field (if it exists in the API response)
    const issueWithQuestions = issue as HealthIssue & { questions?: EmbeddedQuestion[] };
    
    setSelectedId(issue.id);
    setFormState({
      id: issue.id,
      name: issue.name,
      category_id: issue.category_id,
      category_doc_html: issue.category_doc_html ?? "",
      category_doc_text: issue.category_doc_text ?? "",
      why_do_i_have_html: issue.why_do_i_have_html ?? "",
      why_do_i_have_text: issue.why_do_i_have_text ?? "",
      overview: issue.overview,
      content_html: issue.content_html ?? "",
      content_text: issue.content_text ?? "",
      content_json: issue.content_json,
      aliases: issue.aliases,
      severity_class: issue.severity_class,
      red_flag_ids: issue.red_flag_ids,
      baseline_product_ids: issue.baseline_product_ids,
      baseline_remedy_ids: issue.baseline_remedy_ids,
      baseline_product_docs: issue.baseline_product_docs ?? [],
      baseline_remedy_docs: issue.baseline_remedy_docs ?? [],
      status: issue.status,
      questions: normalizeQuestions(issueWithQuestions.questions ?? []),
      related_symptoms: issue.related_symptoms.map((link) => ({
        symptom_id: link.symptom_id,
        weight: link.weight,
        is_hallmark: link.is_hallmark,
        typical: link.typical,
        questions: normalizeQuestions(link.questions ?? []),
        doc_hi_sym_html: link.doc_hi_sym_html,
        doc_hi_sym_text: link.doc_hi_sym_text,
        doc_ingredient_chunks: link.doc_ingredient_chunks,
        doc_remedy_chunks: link.doc_remedy_chunks,
      })),
      foods_to_include: (issue.foods_to_include || []).map((link) => ({
        food_id: link.food_id,
        relationship_type: "include" as FoodRelationshipType,
        priority: link.priority,
        reason: link.reason,
        notes: link.notes,
        doc_html: link.doc_html,
        doc_text: link.doc_text,
      })),
      foods_to_avoid: (issue.foods_to_avoid || []).map((link) => ({
        food_id: link.food_id,
        relationship_type: "avoid" as FoodRelationshipType,
        priority: link.priority,
        reason: link.reason,
        notes: link.notes,
        doc_html: link.doc_html,
        doc_text: link.doc_text,
      })),
    });
    setAliasesText(issue.aliases.join(", "));
    setErrors({});
    setSymptomTemplateId("none");
  };

  const addRelatedSymptom = () => {
    setFormState((prev) => ({
      ...prev,
      related_symptoms: [...prev.related_symptoms, createRelatedSymptom()],
    }));
  };

  const updateRelatedSymptom = (index: number, patch: Partial<DiseaseSymptomLinkInput>) => {
    setFormState((prev) => ({
      ...prev,
      related_symptoms: prev.related_symptoms.map((item, idx) => (idx === index ? { ...item, ...patch } : item)),
    }));
  };

  const removeRelatedSymptom = (index: number) => {
    setFormState((prev) => ({
      ...prev,
      related_symptoms: prev.related_symptoms.filter((_, idx) => idx !== index),
    }));
  };

  const applySymptomTemplate = () => {
    if (symptomTemplateId === "none") {
      toast("Select a symptom first.");
      return;
    }

    const symptom = symptoms.find((item) => item.id === symptomTemplateId);
    if (!symptom) {
      toast("Selected symptom not found.");
      return;
    }

    const aliasList = uniqueValues([...(symptom.synonyms ?? []), ...(symptom.patient_phrases ?? [])]);
    const baselineProducts = symptom.linked_products ?? [];
    const baselineRemedies = symptom.linked_remedies ?? [];

    const baselineProductIds = uniqueValues(baselineProducts.map((link) => link.product_id));
    const baselineRemedyIds = uniqueValues(baselineRemedies.map((link) => link.remedy_id));

    const baselineProductDocs: BaselineProductDoc[] = baselineProducts
      .filter((link) => link.product_id)
      .map((link) => ({
        product_id: link.product_id,
        doc_html: link.doc_html,
        doc_text: link.doc_text,
        ingredient_chunks: link.ingredient_docs ?? [],
        dosage: link.dosage,
      }));

    const baselineRemedyDocs: BaselineRemedyDoc[] = baselineRemedies
      .filter((link) => link.remedy_id)
      .map((link) => ({
        remedy_id: link.remedy_id,
        doc_html: link.doc_html,
        doc_text: link.doc_text,
      }));

    setFormState((prev) => ({
      ...prev,
      id: isEditing ? prev.id : generateHealthIssueId(symptom.name, existingIds),
      name: symptom.name,
      category_id: symptom.category_id || prev.category_id,
      overview: symptom.overview || prev.overview,
      content_html: symptom.content_html ?? prev.content_html ?? "",
      content_text: symptom.content_text ?? prev.content_text ?? "",
      content_json: symptom.content_json ?? prev.content_json,
      aliases: aliasList,
      baseline_product_ids: baselineProductIds,
      baseline_remedy_ids: baselineRemedyIds,
      baseline_product_docs: baselineProductDocs,
      baseline_remedy_docs: baselineRemedyDocs,
      // Treat selected item as a health issue template, not as its own symptom row.
      related_symptoms: prev.related_symptoms.filter((link) => link.symptom_id !== symptom.id),
    }));

    setAliasesText(aliasList.join(", "));
    setErrors((prev) => {
      const next = { ...prev };
      delete next.name;
      delete next.category_id;
      delete next.overview;
      return next;
    });
    toast(`Copied symptom data from ${symptom.name}. Add related symptoms only if needed.`);
  };

  // Food link handlers
  const addFoodToInclude = () => {
    setFormState((prev) => ({
      ...prev,
      foods_to_include: [...prev.foods_to_include, { ...createFoodLink(), relationship_type: "include" }],
    }));
  };

  const addFoodToAvoid = () => {
    setFormState((prev) => ({
      ...prev,
      foods_to_avoid: [...prev.foods_to_avoid, { ...createFoodLink(), relationship_type: "avoid" }],
    }));
  };

  const updateFoodToInclude = (index: number, patch: Partial<HealthIssueFoodLinkInput>) => {
    setFormState((prev) => ({
      ...prev,
      foods_to_include: prev.foods_to_include.map((item, idx) => (idx === index ? { ...item, ...patch } : item)),
    }));
  };

  const updateFoodToAvoid = (index: number, patch: Partial<HealthIssueFoodLinkInput>) => {
    setFormState((prev) => ({
      ...prev,
      foods_to_avoid: prev.foods_to_avoid.map((item, idx) => (idx === index ? { ...item, ...patch } : item)),
    }));
  };

  const removeFoodToInclude = (index: number) => {
    setFormState((prev) => ({
      ...prev,
      foods_to_include: prev.foods_to_include.filter((_, idx) => idx !== index),
    }));
  };

  const removeFoodToAvoid = (index: number) => {
    setFormState((prev) => ({
      ...prev,
      foods_to_avoid: prev.foods_to_avoid.filter((_, idx) => idx !== index),
    }));
  };

  const validateForm = (payload: any): FormErrors => {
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

    // Validate health issue questions
    const validQuestionIdPattern = /^q[0-9a-z_]*$/;
    const knownProductIds = new Set(products.map((product) => product.id));
    
    if (payload.questions && Array.isArray(payload.questions)) {
      for (let questionIndex = 0; questionIndex < payload.questions.length; questionIndex += 1) {
        const question = payload.questions[questionIndex];
        if (!question) continue;
        
        if (!question.text?.trim()) {
          nextErrors[`questions_${questionIndex}`] = `Question text is required (question ${questionIndex + 1})`;
          break;
        }
        
        if (
          (question.type === "single_choice" || question.type === "multi_choice") &&
          (!question.options || question.options.length < 2)
        ) {
          nextErrors[`questions_${questionIndex}`] = `Choice questions need at least 2 options (question ${questionIndex + 1})`;
          break;
        }

        const branchChecks: Array<{ label: "YES" | "NO"; branch?: QuestionFlowDecision }> = [
          { label: "YES", branch: question.on_yes },
          { label: "NO", branch: question.on_no },
        ];

        for (const { label, branch } of branchChecks) {
          if (!branch) continue;

          const nextQuestionId = branch.next_question_id?.trim();
          if (nextQuestionId && !validQuestionIdPattern.test(nextQuestionId)) {
            nextErrors[`questions_${questionIndex}`] = `Invalid next question id in ${label} branch (question ${questionIndex + 1}). Use format like q2`;
            break;
          }

          const branchProducts = branch.products ?? [];
          for (let branchProductIndex = 0; branchProductIndex < branchProducts.length; branchProductIndex += 1) {
            const branchProduct = branchProducts[branchProductIndex];
            const productId = String(branchProduct.product_id ?? "").trim();
            if (!productId) {
              nextErrors[`questions_${questionIndex}`] = `Select a product in ${label} branch (question ${questionIndex + 1}, product ${branchProductIndex + 1})`;
              break;
            }
            if (!knownProductIds.has(productId)) {
              nextErrors[`questions_${questionIndex}`] = `Unknown product id "${productId}" in ${label} branch (question ${questionIndex + 1})`;
              break;
            }
          }

          if (nextErrors[`questions_${questionIndex}`]) {
            break;
          }
        }

        if (nextErrors[`questions_${questionIndex}`]) {
          break;
        }
      }
    }

    const missingRows = payload.related_symptoms
      .map((link: any, index: number) => (!link.symptom_id ? index + 1 : null))
      .filter((value): value is number => value !== null);
    if (missingRows.length > 0) {
      nextErrors.related_symptoms = `Select a symptom for row${missingRows.length > 1 ? "s" : ""}: ${missingRows.join(", ")}`;
    }
    const duplicates = new Set<string>();
    const duplicateIds = new Set<string>();
    payload.related_symptoms.forEach((link: any) => {
      if (link.symptom_id) {
        if (duplicates.has(link.symptom_id)) {
          duplicateIds.add(link.symptom_id);
        } else {
          duplicates.add(link.symptom_id);
        }
      }
    });
    if (duplicateIds.size > 0) {
      const duplicateRows = payload.related_symptoms
        .map((link: any, index: number) => (link.symptom_id && duplicateIds.has(link.symptom_id) ? index + 1 : null))
        .filter((value): value is number => value !== null);
      nextErrors.related_symptoms = `Each related symptom must be unique (duplicate row${duplicateRows.length > 1 ? "s" : ""}: ${duplicateRows.join(", ")})`;
    }
    if (!nextErrors.related_symptoms) {
      for (let rowIndex = 0; rowIndex < payload.related_symptoms.length; rowIndex += 1) {
        const link = payload.related_symptoms[rowIndex];
        const questions = link.questions ?? [];
        for (let questionIndex = 0; questionIndex < questions.length; questionIndex += 1) {
          const question = questions[questionIndex];
          if (!question.text?.trim()) {
            nextErrors.related_symptoms = `Question text is required (symptom row ${rowIndex + 1}, question ${questionIndex + 1})`;
            break;
          }
          if (
            (question.type === "single_choice" || question.type === "multi_choice")
            && (question.options ?? []).length < 2
          ) {
            nextErrors.related_symptoms = `Choice questions need at least 2 options (symptom row ${rowIndex + 1}, question ${questionIndex + 1})`;
            break;
          }

          const branchChecks: Array<{ label: "YES" | "NO"; branch?: QuestionFlowDecision }> = [
            { label: "YES", branch: question.on_yes },
            { label: "NO", branch: question.on_no },
          ];

          for (const { label, branch } of branchChecks) {
            if (!branch) continue;

            const nextQuestionId = branch.next_question_id?.trim();
            if (nextQuestionId && !validQuestionIdPattern.test(nextQuestionId)) {
              nextErrors.related_symptoms = `Invalid next question id in ${label} branch (symptom row ${rowIndex + 1}, question ${questionIndex + 1}). Use format like q2`;
              break;
            }

            const branchProducts = branch.products ?? [];
            for (let branchProductIndex = 0; branchProductIndex < branchProducts.length; branchProductIndex += 1) {
              const branchProduct = branchProducts[branchProductIndex];
              const productId = String(branchProduct.product_id ?? "").trim();
              if (!productId) {
                nextErrors.related_symptoms = `Select a product in ${label} branch (symptom row ${rowIndex + 1}, question ${questionIndex + 1}, product ${branchProductIndex + 1})`;
                break;
              }
              if (!knownProductIds.has(productId)) {
                nextErrors.related_symptoms = `Unknown product id "${productId}" in ${label} branch (symptom row ${rowIndex + 1}, question ${questionIndex + 1})`;
                break;
              }
            }

            if (nextErrors.related_symptoms) {
              break;
            }
          }

          if (nextErrors.related_symptoms) {
            break;
          }
        }
        if (nextErrors.related_symptoms) {
          break;
        }
      }
    }
    return nextErrors;
  };

  const handleSave = async () => {
    const aliases = aliasesText
      .split(",")
      .map((value) => value.trim())
      .filter(Boolean);

    const payload: any = {
      ...formState,
      aliases,
      questions: formState.questions,
    };

    const validationErrors = validateForm(payload);
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) {
      toast("Please fix the highlighted fields.");
      return;
    }

    setIsSaving(true);
    try {
      if (isEditing && selectedId) {
        const updated = await adminApi.updateHealthIssue(selectedId, payload as HealthIssuePayload);
        setHealthIssues((prev) => prev.map((issue) => (issue.id === updated.id ? updated : issue)));
        toast("Saved");
      } else {
        const created = await adminApi.createHealthIssue(payload as HealthIssuePayload);
        setHealthIssues((prev) => [...prev, created]);
        setSelectedId(created.id);
        const createdWithQuestions = created as HealthIssue & { questions?: EmbeddedQuestion[] };
        setFormState({
          id: created.id,
          name: created.name,
          category_id: created.category_id,
          category_doc_html: created.category_doc_html ?? "",
          category_doc_text: created.category_doc_text ?? "",
          why_do_i_have_html: created.why_do_i_have_html ?? "",
          why_do_i_have_text: created.why_do_i_have_text ?? "",
          overview: created.overview,
          content_html: created.content_html ?? "",
          content_text: created.content_text ?? "",
          content_json: created.content_json,
          aliases: created.aliases,
          severity_class: created.severity_class,
          red_flag_ids: created.red_flag_ids,
          baseline_product_ids: created.baseline_product_ids,
          baseline_remedy_ids: created.baseline_remedy_ids,
          baseline_product_docs: created.baseline_product_docs ?? [],
          baseline_remedy_docs: created.baseline_remedy_docs ?? [],
          status: created.status,
          questions: normalizeQuestions(createdWithQuestions.questions ?? []),
          related_symptoms: created.related_symptoms.map((link) => ({
            symptom_id: link.symptom_id,
            weight: link.weight,
            is_hallmark: link.is_hallmark,
            typical: link.typical,
            questions: normalizeQuestions(link.questions ?? []),
            doc_hi_sym_html: link.doc_hi_sym_html,
            doc_hi_sym_text: link.doc_hi_sym_text,
            doc_ingredient_chunks: link.doc_ingredient_chunks,
            doc_remedy_chunks: link.doc_remedy_chunks,
          })),
          foods_to_include: (created.foods_to_include || []).map((link) => ({
            food_id: link.food_id,
            relationship_type: "include" as FoodRelationshipType,
            priority: link.priority,
            reason: link.reason,
            notes: link.notes,
            doc_html: link.doc_html,
            doc_text: link.doc_text,
          })),
          foods_to_avoid: (created.foods_to_avoid || []).map((link) => ({
            food_id: link.food_id,
            relationship_type: "avoid" as FoodRelationshipType,
            priority: link.priority,
            reason: link.reason,
            notes: link.notes,
            doc_html: link.doc_html,
            doc_text: link.doc_text,
          })),
        });
        setAliasesText(created.aliases.join(", "));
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
      const result = await adminApi.deleteHealthIssue(deleteTarget.id);
      setHealthIssues((prev) => prev.filter((issue) => issue.id !== deleteTarget.id));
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
      title="Health Issues"
      description="Create and manage health issues before connecting symptoms and remedies."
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

      {!hasSymptoms && (
        <div className="card-premium p-6 flex flex-col gap-4">
          <div>
            <h3 className="text-[20px] font-semibold text-[hsl(var(--text-primary))]">Create Symptoms First</h3>
            <p className="text-sm text-[hsl(var(--text-secondary))]">
              You must create Symptoms first before creating a Health Issue.
            </p>
          </div>
          <Button asChild className="w-fit">
            <Link to="/symptoms">Go to Symptoms</Link>
          </Button>
        </div>
      )}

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
          <Button onClick={resetForm} disabled={!hasSymptoms}>
            + Add Health Issue
          </Button>
        </div>

        <div className="rounded-[16px] border border-[hsl(var(--stroke-200))] overflow-hidden">
          <Table>
            <TableHeader>
              <TableRow className="bg-[hsl(var(--surface-2))]">
                <TableHead>ID</TableHead>
                <TableHead>Name</TableHead>
                <TableHead>Category</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Updated</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredIssues.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={6} className="text-center text-sm text-[hsl(var(--text-tertiary))]">
                    {isLoading ? "Loading health issues..." : "No health issues found"}
                  </TableCell>
                </TableRow>
              ) : (
                filteredIssues.map((issue) => (
                  <TableRow key={issue.id}>
                    <TableCell className="text-sm text-[hsl(var(--text-primary))]">{issue.id}</TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-primary))]">{issue.name}</TableCell>
                    <TableCell className="text-sm text-[hsl(var(--text-secondary))]">
                      {categoryMap.get(issue.category_id) ?? issue.category_id}
                    </TableCell>
                    <TableCell className="text-xs uppercase tracking-wide text-[hsl(var(--text-secondary))]">
                      {issue.status}
                    </TableCell>
                    <TableCell className="text-xs text-[hsl(var(--text-tertiary))]">
                      {issue.metadata?.last_updated
                        ? new Date(issue.metadata.last_updated).toLocaleDateString()
                        : "—"}
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="inline-flex gap-2">
                        <Button size="sm" variant="outline" onClick={() => handleEdit(issue)}>
                          Edit
                        </Button>
                        <Button size="sm" variant="destructive" onClick={() => setDeleteTarget(issue)}>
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

      {hasSymptoms && (
      <div className="card-premium p-6 space-y-6">
        <div className="flex flex-col gap-1">
          <p className="text-sm text-[hsl(var(--text-secondary))]">
            {isEditing ? `Editing ${formState.id}` : "Create a new health issue"}
          </p>
          <h3 className="text-[20px] font-semibold text-[hsl(var(--text-primary))]">Health Issue Details</h3>
        </div>

        <div className="rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] p-4">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
            <div className="flex-1">
              <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">
                Use Symptom As Health Issue Template
              </label>
              <Select value={symptomTemplateId} onValueChange={setSymptomTemplateId}>
                <SelectTrigger className="h-11 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                  <SelectValue placeholder="Select symptom" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="none">Select symptom</SelectItem>
                  {symptoms.map((symptom) => (
                    <SelectItem key={symptom.id} value={symptom.id}>
                      {symptom.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <Button variant="outline" onClick={applySymptomTemplate}>
              Copy Into Health Issue
            </Button>
          </div>
          <p className="mt-2 text-xs text-[hsl(var(--text-tertiary))]">
            This copies symptom data (overview, aliases, linked products/remedies, docs, and detailed content) into the health issue form and treats it as a health issue, not as its own symptom row.
          </p>
        </div>

        {visibleErrors.length > 0 && (
          <div className="rounded-[12px] border border-[hsl(var(--danger))] bg-[hsl(var(--surface-700))] p-3">
            <p className="text-sm font-medium text-[hsl(var(--danger))]">Please fix these fields:</p>
            <ul className="mt-2 space-y-1 text-xs text-[hsl(var(--danger))]">
              {visibleErrors.map(([field, message]) => {
                // Format the field name for display
                let displayField = field;
                if (field.startsWith('questions_')) {
                  displayField = `Question ${field.split('_')[1]}`;
                } else {
                  displayField = FIELD_LABELS[field] ?? field;
                }
                return (
                  <li key={field}>
                    • {displayField}: {message}
                  </li>
                );
              })}
            </ul>
          </div>
        )}

        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">ID</label>
            <Input value={formState.id} readOnly className="opacity-70" />
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Status</label>
            <Select value={formState.status} onValueChange={(value) => setFormState((prev) => ({ ...prev, status: value as HealthIssueStatus }))}>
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
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Name *</label>
            <Input
              value={formState.name}
              onChange={(event) => setFormState((prev) => ({ ...prev, name: event.target.value }))}
              className={errors.name ? "border-[hsl(var(--danger))] focus-visible:ring-[hsl(var(--danger))]" : undefined}
              aria-invalid={Boolean(errors.name)}
            />
            {errors.name && <p className="text-xs text-[hsl(var(--danger))] mt-1">{errors.name}</p>}
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Category *</label>
            <div className="flex items-center gap-2">
              <Select
                value={formState.category_id || undefined}
                onValueChange={(value) => setFormState((prev) => ({ ...prev, category_id: value }))}
                disabled={categories.length === 0}
              >
                <SelectTrigger
                  className={`h-11 rounded-[12px] border bg-[hsl(var(--surface-600))] ${
                    errors.category_id
                      ? "border-[hsl(var(--danger))] focus:ring-[hsl(var(--danger))]"
                      : "border-[hsl(var(--stroke-100))]"
                  }`}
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
              {formState.category_id && (
                <Button
                  variant="outline"
                  size="sm"
                  className="text-xs shrink-0"
                  onClick={() => setCategoryDocOpen(true)}
                >
                  {formState.category_doc_html ? "Edit Doc" : "Add Doc"}
                </Button>
              )}
            </div>
            {categories.length === 0 && (
              <p className="text-xs text-[hsl(var(--text-tertiary))] mt-1">No categories available yet.</p>
            )}
            {errors.category_id && (
              <p className="text-xs text-[hsl(var(--danger))] mt-1">{errors.category_id}</p>
            )}
          </div>
        </div>

        <div>
          <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Overview *</label>
          <Textarea
            value={formState.overview}
            onChange={(event) => setFormState((prev) => ({ ...prev, overview: event.target.value }))}
            className={`min-h-[140px] bg-[hsl(var(--surface-600))] rounded-[12px] ${
              errors.overview
                ? "border-[hsl(var(--danger))] focus-visible:ring-[hsl(var(--danger))]"
                : "border-[hsl(var(--stroke-100))]"
            }`}
            aria-invalid={Boolean(errors.overview)}
          />
          {errors.overview && <p className="text-xs text-[hsl(var(--danger))] mt-1">{errors.overview}</p>}
        </div>

        <div>
          <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">
            Why do I have {formState.name || "this health issue"}?
          </label>
          <Textarea
            value={formState.why_do_i_have_html ?? ""}
            onChange={(event) =>
              setFormState((prev) => ({
                ...prev,
                why_do_i_have_html: event.target.value,
                why_do_i_have_text: event.target.value,
              }))
            }
            placeholder="Explain possible causes or reasons a person might have this condition..."
            className="min-h-[120px] bg-[hsl(var(--surface-600))] rounded-[12px] border-[hsl(var(--stroke-100))]"
          />
        </div>

        {/* Health Issue Questions Section */}
        <div className="space-y-4">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h4 className="text-[18px] font-semibold text-[hsl(var(--text-primary))]">Health Issue Questions</h4>
              <p className="text-xs text-[hsl(var(--text-tertiary))]">
                Questions to ask users when they select this health issue. These help gather specific information about their condition.
              </p>
            </div>
            <Button 
              variant="outline" 
              onClick={() => setHealthIssueQuestionsOpen(true)}
            >
              Manage Questions ({formState.questions.length})
            </Button>
          </div>
          
          {formState.questions.length > 0 && (
            <div className="rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] p-3">
              <p className="text-sm text-[hsl(var(--text-secondary))] mb-2">Question Summary:</p>
              <ul className="space-y-1">
                {formState.questions.slice(0, 3).map((q, idx) => (
                  <li key={idx} className="text-xs text-[hsl(var(--text-tertiary))]">
                    • {q.text} ({q.type})
                  </li>
                ))}
                {formState.questions.length > 3 && (
                  <li className="text-xs text-[hsl(var(--text-tertiary))]">
                    • ...and {formState.questions.length - 3} more
                  </li>
                )}
              </ul>
            </div>
          )}
          
          {/* Display question-specific errors */}
          {Object.entries(errors)
            .filter(([key]) => key.startsWith('questions_'))
            .map(([key, message]) => (
              <p key={key} className="text-xs text-[hsl(var(--danger))]">{message}</p>
            ))}
        </div>

        {isEditing && selectedIssue && (
          <ContentEditorCallout
            label="Detailed health issue content"
            hasContent={Boolean(selectedIssue.content_html || selectedIssue.content_text)}
            onWrite={() => navigate(`/content/health-issues/${selectedIssue.id}`)}
          />
        )}

        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Aliases</label>
            <Input
              placeholder="Comma-separated"
              value={aliasesText}
              onChange={(event) => setAliasesText(event.target.value)}
            />
          </div>
          <div>
            <label className="block text-label mb-2 text-[hsl(var(--text-secondary))]">Severity Class</label>
            <Select
              value={formState.severity_class ?? "none"}
              onValueChange={(value) =>
                setFormState((prev) => ({
                  ...prev,
                  severity_class: value === "none" ? undefined : (value as SeverityClass),
                }))
              }
            >
              <SelectTrigger className="h-11 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                <SelectValue placeholder="Select severity" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="none">Not set</SelectItem>
                {severityOptions.map((severity) => (
                  <SelectItem key={severity} value={severity}>
                    {severity}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>

        <div className="grid gap-6 md:grid-cols-3">
          <div className="space-y-2">
            <label className="block text-label text-[hsl(var(--text-secondary))]">Red Flags</label>
            <MultiSelect
              options={redFlags.map((flag) => ({ id: flag.id, label: flag.name, description: flag.urgency }))}
              selected={formState.red_flag_ids}
              onChange={(values) => setFormState((prev) => ({ ...prev, red_flag_ids: values }))}
              emptyLabel="No red flags available"
            />
          </div>
          <div className="space-y-2">
            <label className="block text-label text-[hsl(var(--text-secondary))]">Baseline Products</label>
            <MultiSelect
              options={products.map((product) => ({ id: product.id, label: product.name, description: product.brand }))}
              selected={formState.baseline_product_ids}
              onChange={(values) => setFormState((prev) => ({ ...prev, baseline_product_ids: values }))}
              emptyLabel="No products available"
            />
            {formState.baseline_product_ids.length > 0 && (
              <div className="flex flex-wrap gap-1 mt-1">
                {formState.baseline_product_ids.map((pid) => {
                  const prod = products.find((p) => p.id === pid);
                  const hasDoc = formState.baseline_product_docs.some(
                    (d) => d.product_id === pid && (d.doc_html || d.ingredient_chunks?.some((ic) => ic.doc_html)),
                  );
                  return (
                    <Button
                      key={pid}
                      variant="outline"
                      size="sm"
                      className="text-xs"
                      onClick={() => setBaselineProductDocId(pid)}
                    >
                      {hasDoc ? "Edit Doc" : "Add Doc"}: {prod?.name ?? pid}
                    </Button>
                  );
                })}
              </div>
            )}
          </div>
          <div className="space-y-2">
            <label className="block text-label text-[hsl(var(--text-secondary))]">Baseline Remedies</label>
            <MultiSelect
              options={remedies.map((remedy) => ({ id: remedy.id, label: remedy.name, description: remedy.action_type }))}
              selected={formState.baseline_remedy_ids}
              onChange={(values) => setFormState((prev) => ({ ...prev, baseline_remedy_ids: values }))}
              emptyLabel="No remedies available"
            />
            {formState.baseline_remedy_ids.length > 0 && (
              <div className="flex flex-wrap gap-1 mt-1">
                {formState.baseline_remedy_ids.map((rid) => {
                  const rem = remedies.find((r) => r.id === rid);
                  const hasDoc = formState.baseline_remedy_docs.some(
                    (d) => d.remedy_id === rid && d.doc_html,
                  );
                  return (
                    <Button
                      key={rid}
                      variant="outline"
                      size="sm"
                      className="text-xs"
                      onClick={() => setBaselineRemedyDocId(rid)}
                    >
                      {hasDoc ? "Edit Doc" : "Add Doc"}: {rem?.name ?? rid}
                    </Button>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        <div
          className={`space-y-4 ${errors.related_symptoms ? "rounded-[12px] border border-[hsl(var(--danger))] p-3" : ""}`}
        >
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h4 className="text-[18px] font-semibold text-[hsl(var(--text-primary))]">Related Symptoms</h4>
              <p className="text-xs text-[hsl(var(--text-tertiary))]">
                Optional. Add symptoms that belong to this health issue context.
              </p>
            </div>
            <Button variant="outline" onClick={addRelatedSymptom}>
              + Add Symptom Link
            </Button>
          </div>

          {formState.related_symptoms.length === 0 ? (
            <p className="text-sm text-[hsl(var(--text-tertiary))]">No symptoms linked yet (optional).</p>
          ) : (
            <div className="space-y-3">
              {formState.related_symptoms.map((link, index) => (
                (() => {
                  const rowHasSymptomError =
                    relatedSymptomErrorState.missingRows.has(index)
                    || relatedSymptomErrorState.duplicateRows.has(index);
                  return (
                <div
                  key={`${link.symptom_id}-${index}`}
                  className={`grid gap-3 rounded-[16px] border bg-[hsl(var(--surface-700))] p-4 md:grid-cols-6 ${
                    rowHasSymptomError ? "border-[hsl(var(--danger))]" : "border-[hsl(var(--stroke-200))]"
                  }`}
                >
                  <div className="md:col-span-2">
                    <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Symptom</label>
                    <Select
                      value={link.symptom_id || undefined}
                      onValueChange={(value) => updateRelatedSymptom(index, { symptom_id: value })}
                    >
                      <SelectTrigger
                        className={`h-11 rounded-[12px] border bg-[hsl(var(--surface-600))] ${
                          rowHasSymptomError ? "border-[hsl(var(--danger))]" : "border-[hsl(var(--stroke-100))]"
                        }`}
                      >
                        <SelectValue placeholder="Select symptom" />
                      </SelectTrigger>
                      <SelectContent>
                        {symptoms.map((symptom) => (
                          <SelectItem key={symptom.id} value={symptom.id}>
                            {symptom.name}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    {rowHasSymptomError && (
                      <p className="mt-1 text-xs text-[hsl(var(--danger))]">
                        {relatedSymptomErrorState.missingRows.has(index)
                          ? "Symptom is required."
                          : "Duplicate symptom in related list."}
                      </p>
                    )}
                  </div>
                  <div>
                    <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Weight</label>
                    <Input
                      type="number"
                      min={0}
                      max={1}
                      step={0.1}
                      value={link.weight}
                      onChange={(event) => {
                        const parsed = Number(event.target.value);
                        updateRelatedSymptom(index, { weight: Number.isNaN(parsed) ? 0 : parsed });
                      }}
                    />
                  </div>
                  <div>
                    <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Typical</label>
                    <Select
                      value={link.typical}
                      onValueChange={(value) => updateRelatedSymptom(index, { typical: value as Typicality })}
                    >
                      <SelectTrigger className="h-11 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                        <SelectValue placeholder="Typicality" />
                      </SelectTrigger>
                      <SelectContent>
                        {typicalOptions.map((typical) => (
                          <SelectItem key={typical} value={typical}>
                            {typical.replace(/_/g, " ")}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="flex items-center gap-3">
                    <div>
                      <label className="block text-xs text-[hsl(var(--text-tertiary))] mb-1">Hallmark</label>
                      <Switch
                        checked={link.is_hallmark}
                        onCheckedChange={(checked) => updateRelatedSymptom(index, { is_hallmark: checked })}
                      />
                    </div>
                  </div>
                  <div className="flex items-end justify-end gap-2">
                    <Button
                      variant="outline"
                      onClick={() => setQuestionDialogIndex(index)}
                    >
                      Questions ({(link.questions ?? []).length})
                    </Button>
                    <Button
                      variant="outline"
                      onClick={() => setDocDialogIndex(index)}
                    >
                      {(link.doc_hi_sym_html
                        || (link.doc_ingredient_chunks && link.doc_ingredient_chunks.length > 0)
                        || (link.doc_remedy_chunks && link.doc_remedy_chunks.length > 0))
                        ? "Edit Docs" : "Add Document"}
                    </Button>
                    <Button variant="outline" onClick={() => removeRelatedSymptom(index)}>
                      Remove
                    </Button>
                  </div>
                </div>
                  );
                })()
              ))}
            </div>
          )}

          {errors.related_symptoms && (
            <p className="text-xs text-[hsl(var(--danger))]">{errors.related_symptoms}</p>
          )}
        </div>

        {/* Foods to Include Section */}
        <div className="space-y-4">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h4 className="text-[18px] font-semibold text-[hsl(var(--text-primary))]">Foods to Include</h4>
              <p className="text-xs text-[hsl(var(--text-tertiary))]">
                Foods that are beneficial for this health issue.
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
                Foods that may worsen this health issue.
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
      )}

      {healthIssueQuestionsOpen && (
        <HealthIssueQuestionsDialog
          open
          healthIssueName={formState.name || "this health issue"}
          initialQuestions={formState.questions}
          products={products}
          onSave={(questions) => {
            setFormState((prev) => ({ ...prev, questions }));
            setHealthIssueQuestionsOpen(false);
          }}
          onClose={() => setHealthIssueQuestionsOpen(false)}
        />
      )}

      {questionDialogIndex !== null && formState.related_symptoms[questionDialogIndex] && (
        <SymptomQuestionsDialog
          open
          symptomName={
            symptoms.find((s) => s.id === formState.related_symptoms[questionDialogIndex].symptom_id)?.name
            ?? formState.related_symptoms[questionDialogIndex].symptom_id
            ?? "Symptom"
          }
          healthIssueName={formState.name || "this health issue"}
          initialQuestions={formState.related_symptoms[questionDialogIndex].questions ?? []}
          products={products}
          onSave={(questions) => {
            updateRelatedSymptom(questionDialogIndex, { questions });
            setQuestionDialogIndex(null);
          }}
          onClose={() => setQuestionDialogIndex(null)}
        />
      )}

      {docDialogIndex !== null && formState.related_symptoms[docDialogIndex] && (
        <SymptomDocDialog
          open
          symptomId={formState.related_symptoms[docDialogIndex].symptom_id}
          symptomName={
            symptoms.find((s) => s.id === formState.related_symptoms[docDialogIndex].symptom_id)?.name
            ?? formState.related_symptoms[docDialogIndex].symptom_id
            ?? "Symptom"
          }
          healthIssueName={formState.name || "this health issue"}
          initialHiSym={formState.related_symptoms[docDialogIndex].doc_hi_sym_html ?? ""}
          initialIngredientChunks={formState.related_symptoms[docDialogIndex].doc_ingredient_chunks ?? []}
          initialRemedyChunks={formState.related_symptoms[docDialogIndex].doc_remedy_chunks ?? []}
          products={products}
          remedies={remedies}
          linkedProductIds={
            new Set(
              (symptoms.find((s) => s.id === formState.related_symptoms[docDialogIndex].symptom_id)
                ?.linked_products ?? [])
                .map((link) => link.product_id),
            )
          }
          linkedRemedyIds={
            new Set(
              (symptoms.find((s) => s.id === formState.related_symptoms[docDialogIndex].symptom_id)
                ?.linked_remedies ?? [])
                .map((link) => link.remedy_id),
            )
          }
          onSave={(hiSymHtml, hiSymText, ingredientChunks, remedyChunks) => {
            updateRelatedSymptom(docDialogIndex, {
              doc_hi_sym_html: hiSymHtml,
              doc_hi_sym_text: hiSymText,
              doc_ingredient_chunks: ingredientChunks,
              doc_remedy_chunks: remedyChunks,
            });
            setDocDialogIndex(null);
          }}
          onClose={() => setDocDialogIndex(null)}
        />
      )}

      {baselineProductDocId && (
        <BaselineProductDocDialog
          open
          product={products.find((p) => p.id === baselineProductDocId)}
          initialDoc={formState.baseline_product_docs.find((d) => d.product_id === baselineProductDocId)}
          onSave={(doc) => {
            setFormState((prev) => ({
              ...prev,
              baseline_product_docs: [
                ...prev.baseline_product_docs.filter((d) => d.product_id !== doc.product_id),
                doc,
              ],
            }));
            setBaselineProductDocId(null);
          }}
          onClose={() => setBaselineProductDocId(null)}
        />
      )}

      {baselineRemedyDocId && (
        <BaselineRemedyDocDialog
          open
          remedyName={remedies.find((r) => r.id === baselineRemedyDocId)?.name ?? baselineRemedyDocId}
          remedyId={baselineRemedyDocId}
          initialDoc={formState.baseline_remedy_docs.find((d) => d.remedy_id === baselineRemedyDocId)}
          onSave={(doc) => {
            setFormState((prev) => ({
              ...prev,
              baseline_remedy_docs: [
                ...prev.baseline_remedy_docs.filter((d) => d.remedy_id !== doc.remedy_id),
                doc,
              ],
            }));
            setBaselineRemedyDocId(null);
          }}
          onClose={() => setBaselineRemedyDocId(null)}
        />
      )}

      {categoryDocOpen && formState.category_id && (
        <CategoryDocDialog
          open
          categoryName={categoryMap.get(formState.category_id) ?? formState.category_id}
          healthIssueName={formState.name}
          initialHtml={formState.category_doc_html ?? ""}
          onSave={(html, text) => {
            setFormState((prev) => ({ ...prev, category_doc_html: html, category_doc_text: text }));
            setCategoryDocOpen(false);
          }}
          onClose={() => setCategoryDocOpen(false)}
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
            healthIssueName={formState.name}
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
          <DialogHeader>
            <DialogTitle>Delete health issue</DialogTitle>
            <DialogDescription>
              This will permanently remove {deleteTarget?.name ?? "this entry"}. This cannot be undone.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={handleDelete}>Delete</AlertDialogAction>
          </DialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </AdminShell>
  );
};

export default HealthIssuesPage;