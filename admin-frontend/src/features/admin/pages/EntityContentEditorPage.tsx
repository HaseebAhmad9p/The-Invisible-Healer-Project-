import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import Underline from "@tiptap/extension-underline";
import Link from "@tiptap/extension-link";
import Image from "@tiptap/extension-image";
import TextAlign from "@tiptap/extension-text-align";
import Placeholder from "@tiptap/extension-placeholder";
import { AdminLayout } from "@/layouts/AdminLayout";
import { adminApi } from "../api/adminApi";
import { getErrorMessage } from "../utils/errorMessage";
import { cn } from "@/lib/utils";
import type {
  Category,
  Food,
  FoodSymptomLinkInput,
  HealthIssue,
  HealthIssueFoodLinkInput,
  DiseaseSymptomLinkInput,
  Product,
  Remedy,
  Symptom,
} from "../types";
import { Button } from "@/shared/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/shared/components/ui/select";
import { toast } from "@/shared/components/ui/sonner";
import {
  AlignCenter,
  AlignJustify,
  AlignLeft,
  AlignRight,
  Bold,
  ImagePlus,
  Italic,
  Link as LinkIcon,
  List,
  ListOrdered,
  Redo2,
  Undo2,
  Underline as UnderlineIcon,
} from "lucide-react";

type HeadingLevel = "paragraph" | "h1" | "h2" | "h3";

type EntityType = "health-issues" | "symptoms" | "remedies" | "products" | "categories" | "foods";

type EntityConfig<T> = {
  label: string;
  listPath: string;
  get: (id: string) => Promise<T>;
  update: (id: string, payload: Record<string, unknown>) => Promise<T>;
  getTitle: (entity: T) => string;
  getContent: (entity: T) => string;
  buildPayload: (entity: T, content_html: string, content_text: string) => Record<string, unknown>;
};

type EditorViewLike = {
  state: {
    schema: {
      nodes: {
        image?: {
          create: (attrs: { src: string }) => unknown;
        };
      };
    };
    tr: {
      replaceSelectionWith: (node: unknown) => {
        scrollIntoView: () => unknown;
      };
    };
  };
  dispatch: (transaction: unknown) => void;
};

const defineEntityConfig = <T,>(config: EntityConfig<T>) => config as EntityConfig<unknown>;

const headingOptions: { value: HeadingLevel; label: string }[] = [
  { value: "paragraph", label: "Paragraph" },
  { value: "h1", label: "Heading 1" },
  { value: "h2", label: "Heading 2" },
  { value: "h3", label: "Heading 3" },
];

const headingLevelMap: Record<Exclude<HeadingLevel, "paragraph">, 1 | 2 | 3> = {
  h1: 1,
  h2: 2,
  h3: 3,
};

const toEditorContent = (value?: string) => {
  if (!value) return "";
  const hasHtml = /<[^>]+>/.test(value);
  if (hasHtml) return value;

  const escaped = value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");

  const blocks = escaped
    .split(/\n{2,}/)
    .map((block) => block.trim())
    .filter(Boolean);

  if (blocks.length === 0) return "";
  return blocks.map((block) => `<p>${block.replace(/\n/g, "<br />")}</p>`).join("");
};

const stripHtml = (value: string) =>
  value
    .replace(/<[^>]+>/g, " ")
    .replace(/\s+/g, " ")
    .trim();

const insertPastedImage = (view: EditorViewLike, event: ClipboardEvent): boolean => {
  const clipboardItems = Array.from(event.clipboardData?.items || []);
  const imageItem = clipboardItems.find((item) => item.kind === "file" && item.type.startsWith("image/"));
  if (!imageItem) {
    return false;
  }

  const imageFile = imageItem.getAsFile();
  if (!imageFile) {
    return false;
  }

  const reader = new FileReader();
  reader.onload = () => {
    const dataUrl = reader.result;
    if (typeof dataUrl !== "string") {
      return;
    }
    const imageNodeType = view.state.schema.nodes.image;
    if (!imageNodeType) {
      return;
    }
    const imageNode = imageNodeType.create({ src: dataUrl });
    const transaction = view.state.tr.replaceSelectionWith(imageNode).scrollIntoView();
    view.dispatch(transaction);
  };
  reader.readAsDataURL(imageFile);
  return true;
};

const toDiseaseSymptomInputs = (links: HealthIssue["related_symptoms"]): DiseaseSymptomLinkInput[] =>
  links.map((link) => ({
    symptom_id: link.symptom_id,
    weight: link.weight,
    is_hallmark: link.is_hallmark,
    typical: link.typical,
    doc_hi_sym_html: link.doc_hi_sym_html,
    doc_hi_sym_text: link.doc_hi_sym_text,
    doc_ingredient_chunks: link.doc_ingredient_chunks,
    doc_remedy_chunks: link.doc_remedy_chunks,
  }));

const toFoodLinkInputs = (links: HealthIssue["foods_to_include"]): HealthIssueFoodLinkInput[] =>
  links.map((link) => ({
    food_id: link.food_id,
    relationship_type: link.relationship_type,
    priority: link.priority,
    reason: link.reason,
    notes: link.notes,
    doc_html: link.doc_html,
    doc_text: link.doc_text,
  }));

const toFoodSymptomInputs = (links: Food["linked_symptoms"]): FoodSymptomLinkInput[] =>
  links.map((link) => ({
    symptom_id: link.symptom_id,
    relationship_type: link.relationship_type,
    priority: link.priority,
    reason: link.reason,
  }));

const ENTITY_CONFIG: Record<EntityType, EntityConfig<unknown>> = {
  "health-issues": defineEntityConfig<HealthIssue>({
    label: "Health Issue",
    listPath: "/health-issues",
    get: adminApi.getHealthIssue,
    update: adminApi.updateHealthIssue,
    getTitle: (entity: HealthIssue) => entity.name,
    getContent: (entity: HealthIssue) => entity.content_html ?? "",
    buildPayload: (entity: HealthIssue, content_html: string, content_text: string) => ({
      id: entity.id,
      name: entity.name,
      category_id: entity.category_id,
      category_doc_html: entity.category_doc_html,
      category_doc_text: entity.category_doc_text,
      overview: entity.overview,
      content_html,
      content_text,
      content_json: entity.content_json,
      aliases: entity.aliases ?? [],
      severity_class: entity.severity_class,
      red_flag_ids: entity.red_flag_ids ?? [],
      baseline_product_ids: entity.baseline_product_ids ?? [],
      baseline_remedy_ids: entity.baseline_remedy_ids ?? [],
      baseline_product_docs: entity.baseline_product_docs ?? [],
      baseline_remedy_docs: entity.baseline_remedy_docs ?? [],
      questions: entity.questions ?? [],
      status: entity.status,
      related_symptoms: toDiseaseSymptomInputs(entity.related_symptoms ?? []),
      foods_to_include: toFoodLinkInputs(entity.foods_to_include ?? []),
      foods_to_avoid: toFoodLinkInputs(entity.foods_to_avoid ?? []),
    }),
  }),
  symptoms: defineEntityConfig<Symptom>({
    label: "Symptom",
    listPath: "/symptoms",
    get: adminApi.getSymptom,
    update: adminApi.updateSymptom,
    getTitle: (entity: Symptom) => entity.name,
    getContent: (entity: Symptom) => entity.content_html ?? "",
    buildPayload: (entity: Symptom, content_html: string, content_text: string) => ({
      id: entity.id,
      name: entity.name,
      overview: entity.overview,
      content_html,
      content_text,
      content_json: entity.content_json,
      category_id: entity.category_id,
      patient_phrases: entity.patient_phrases ?? [],
      synonyms: entity.synonyms ?? [],
      baseline_priority: entity.baseline_priority,
      linked_products: entity.linked_products ?? [],
      linked_remedies: entity.linked_remedies ?? [],
    }),
  }),
  remedies: defineEntityConfig<Remedy>({
    label: "Remedy",
    listPath: "/remedies",
    get: adminApi.getRemedy,
    update: adminApi.updateRemedy,
    getTitle: (entity: Remedy) => entity.name,
    getContent: (entity: Remedy) => entity.content_html ?? "",
    buildPayload: (entity: Remedy, content_html: string, content_text: string) => ({
      id: entity.id,
      name: entity.name,
      category_id: entity.category_id,
      action_type: entity.action_type,
      instructions: entity.instructions,
      content_html,
      content_text,
      content_json: entity.content_json,
      dosage_amount: entity.dosage_amount,
      duration: entity.duration,
      warnings: entity.warnings ?? [],
    }),
  }),
  products: defineEntityConfig<Product>({
    label: "Product",
    listPath: "/products",
    get: adminApi.getProduct,
    update: adminApi.updateProduct,
    getTitle: (entity: Product) => entity.name,
    getContent: (entity: Product) => entity.content_html ?? "",
    buildPayload: (entity: Product, content_html: string, content_text: string) => ({
      id: entity.id,
      name: entity.name,
      brand: entity.brand,
      category_id: entity.category_id,
      npn: entity.npn,
      content_html,
      content_text,
      content_json: entity.content_json,
      image_urls: entity.image_urls ?? [],
      formulation: entity.formulation ?? [],
      warnings: entity.warnings ?? [],
      recommended_dosage: entity.recommended_dosage,
      duration_of_use: entity.duration_of_use,
      directions: entity.directions,
      flags: entity.flags,
    }),
  }),
  categories: defineEntityConfig<Category>({
    label: "Category",
    listPath: "/categories",
    get: adminApi.getCategory,
    update: adminApi.updateCategory,
    getTitle: (entity: Category) => entity.name,
    getContent: (entity: Category) => entity.content_html ?? "",
    buildPayload: (entity: Category, content_html: string, content_text: string) => ({
      id: entity.id,
      name: entity.name,
      description: entity.description,
      parent_category_id: entity.parent_category_id ?? null,
      content_html,
      content_text,
      content_json: entity.content_json,
      status: entity.status,
    }),
  }),
  foods: defineEntityConfig<Food>({
    label: "Food",
    listPath: "/foods",
    get: adminApi.getFood,
    update: adminApi.updateFood,
    getTitle: (entity: Food) => entity.name,
    getContent: (entity: Food) => entity.content_html ?? "",
    buildPayload: (entity: Food, content_html: string, content_text: string) => ({
      id: entity.id,
      name: entity.name,
      category_id: entity.category_id,
      overview: entity.overview,
      content_html,
      content_text,
      content_json: entity.content_json,
      benefits: entity.benefits ?? [],
      risks: entity.risks ?? [],
      nutritional_context: entity.nutritional_context,
      preparation_tips: entity.preparation_tips,
      serving_suggestions: entity.serving_suggestions,
      tags: entity.tags ?? [],
      aliases: entity.aliases ?? [],
      image_url: entity.image_url,
      status: entity.status,
      linked_symptoms: toFoodSymptomInputs(entity.linked_symptoms ?? []),
    }),
  }),
};

const EntityContentEditorPage = () => {
  const { entityType, id } = useParams();
  const navigate = useNavigate();
  const config = entityType ? ENTITY_CONFIG[entityType as EntityType] : undefined;
  const [entity, setEntity] = useState<unknown | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false);
  const [toolbarVersion, setToolbarVersion] = useState(0);
  const initialLoadRef = useRef(true);

  const editor = useEditor({
    extensions: [
      StarterKit,
      Underline,
      Link.configure({ openOnClick: false }),
      Image.configure({ inline: false, allowBase64: true }),
      TextAlign.configure({ types: ["heading", "paragraph"] }),
      Placeholder.configure({ placeholder: "Start writing detailed content..." }),
    ],
    content: "",
    onUpdate: () => {
      if (initialLoadRef.current) return;
      setHasUnsavedChanges(true);
      setToolbarVersion((version) => version + 1);
    },
    onSelectionUpdate: () => {
      if (initialLoadRef.current) return;
      setToolbarVersion((version) => version + 1);
    },
    editorProps: {
      handlePaste: (view, event) => insertPastedImage(view, event),
    },
  });

  const headingValue = useMemo<HeadingLevel>(() => {
    if (!editor) return "paragraph";
    if (editor.isActive("heading", { level: 1 })) return "h1";
    if (editor.isActive("heading", { level: 2 })) return "h2";
    if (editor.isActive("heading", { level: 3 })) return "h3";
    return "paragraph";
  }, [editor, toolbarVersion]);

  const showIdleCaret = useMemo(() => {
    if (!editor || isLoading) return false;
    return editor.isEmpty;
  }, [editor, isLoading, toolbarVersion]);

  useEffect(() => {
    if (!config || !id) return;

    const loadEntity = async () => {
      setIsLoading(true);
      try {
        const data = await config.get(id);
        setEntity(data);
      } catch (error) {
        console.error(error);
        toast(getErrorMessage(error, "Failed to load content"));
      } finally {
        setIsLoading(false);
      }
    };

    loadEntity();
  }, [config, id]);

  useEffect(() => {
    if (!editor || !entity || !config) return;
    initialLoadRef.current = true;
    editor.commands.setContent(toEditorContent(config.getContent(entity)));
    setHasUnsavedChanges(false);
    setToolbarVersion((version) => version + 1);
    requestAnimationFrame(() => {
      initialLoadRef.current = false;
    });
  }, [editor, entity, config]);

  useEffect(() => {
    const handleBeforeUnload = (event: BeforeUnloadEvent) => {
      if (!hasUnsavedChanges) return;
      event.preventDefault();
      event.returnValue = "";
    };

    window.addEventListener("beforeunload", handleBeforeUnload);
    return () => window.removeEventListener("beforeunload", handleBeforeUnload);
  }, [hasUnsavedChanges]);

  const handleSave = async () => {
    if (!editor || !id || !config || !entity) return;
    setIsSaving(true);
    try {
      const content_html = editor.getHTML();
      const content_text = stripHtml(content_html);
      const payload = config.buildPayload(entity, content_html, content_text);
      await config.update(id, payload);
      setHasUnsavedChanges(false);
      toast("Content saved");
      navigate(config.listPath);
    } catch (error) {
      console.error(error);
      toast(getErrorMessage(error, "Failed to save content"));
    } finally {
      setIsSaving(false);
    }
  };

  const handleBack = () => {
    if (hasUnsavedChanges && !window.confirm("You have unsaved changes. Leave without saving?")) {
      return;
    }
    if (config) {
      navigate(config.listPath);
    } else {
      navigate("/dashboard");
    }
  };

  const handleHeadingChange = (value: HeadingLevel) => {
    if (!editor) return;
    if (value === "paragraph") {
      editor.chain().focus().setParagraph().run();
      return;
    }
    const level = headingLevelMap[value];
    editor.chain().focus().setHeading({ level }).run();
  };

  const handleLink = () => {
    if (!editor) return;
    const previousUrl = editor.getAttributes("link").href as string | undefined;
    const url = window.prompt("Enter URL", previousUrl || "https://");
    if (url === null) return;
    if (url.trim() === "") {
      editor.chain().focus().unsetLink().run();
      return;
    }
    editor.chain().focus().extendMarkRange("link").setLink({ href: url }).run();
  };

  const handleImage = () => {
    if (!editor) return;
    const url = window.prompt("Image URL");
    if (!url) return;
    editor.chain().focus().setImage({ src: url }).run();
  };

  if (!config || !id) {
    return (
      <AdminLayout>
        <div className="flex items-center justify-center min-h-[60vh]">
          <p className="text-muted-foreground">Content editor unavailable.</p>
        </div>
      </AdminLayout>
    );
  }

  if (!isLoading && !entity) {
    return (
      <AdminLayout>
        <div className="flex items-center justify-center min-h-[60vh]">
          <p className="text-muted-foreground">{config.label} not found.</p>
        </div>
      </AdminLayout>
    );
  }

  return (
    <AdminLayout>
      <div className="flex flex-col min-h-[calc(100vh-56px)]">
        <div className="sticky top-0 z-20 border-b border-border bg-background/95 backdrop-blur">
          <div className="flex flex-col gap-3 p-4 lg:flex-row lg:items-center lg:justify-between">
            <div className="flex items-center gap-3">
              <Button variant="outline" onClick={handleBack}>
                Back
              </Button>
              <div>
                <p className="text-sm text-muted-foreground">{config.label} content</p>
                <h1 className="text-lg font-semibold text-foreground">
                  {entity ? config.getTitle(entity) : "Loading..."}
                </h1>
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Select value={headingValue} onValueChange={handleHeadingChange}>
                <SelectTrigger className="w-[160px]">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {headingOptions.map((option) => (
                    <SelectItem key={option.value} value={option.value}>
                      {option.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <Button onClick={handleSave} disabled={isSaving}>
                {isSaving ? "Saving..." : "Save"}
              </Button>
            </div>
          </div>
          <div className="border-t border-border bg-background/80">
            <div className="flex flex-wrap gap-2 p-3">
              <div className="flex items-center gap-1 rounded-md border border-border bg-background/60 p-1">
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  className={cn("h-8 w-8", editor?.isActive("bold") && "bg-secondary")}
                  onClick={() => editor?.chain().focus().toggleBold().run()}
                >
                  <Bold className="h-4 w-4" />
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  className={cn("h-8 w-8", editor?.isActive("italic") && "bg-secondary")}
                  onClick={() => editor?.chain().focus().toggleItalic().run()}
                >
                  <Italic className="h-4 w-4" />
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  className={cn("h-8 w-8", editor?.isActive("underline") && "bg-secondary")}
                  onClick={() => editor?.chain().focus().toggleUnderline().run()}
                >
                  <UnderlineIcon className="h-4 w-4" />
                </Button>
              </div>

              <div className="flex items-center gap-1 rounded-md border border-border bg-background/60 p-1">
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  className={cn("h-8 w-8", editor?.isActive("bulletList") && "bg-secondary")}
                  onClick={() => editor?.chain().focus().toggleBulletList().run()}
                >
                  <List className="h-4 w-4" />
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  className={cn("h-8 w-8", editor?.isActive("orderedList") && "bg-secondary")}
                  onClick={() => editor?.chain().focus().toggleOrderedList().run()}
                >
                  <ListOrdered className="h-4 w-4" />
                </Button>
              </div>

              <div className="flex items-center gap-1 rounded-md border border-border bg-background/60 p-1">
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  className={cn("h-8 w-8", editor?.isActive({ textAlign: "left" }) && "bg-secondary")}
                  onClick={() => editor?.chain().focus().setTextAlign("left").run()}
                >
                  <AlignLeft className="h-4 w-4" />
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  className={cn("h-8 w-8", editor?.isActive({ textAlign: "center" }) && "bg-secondary")}
                  onClick={() => editor?.chain().focus().setTextAlign("center").run()}
                >
                  <AlignCenter className="h-4 w-4" />
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  className={cn("h-8 w-8", editor?.isActive({ textAlign: "right" }) && "bg-secondary")}
                  onClick={() => editor?.chain().focus().setTextAlign("right").run()}
                >
                  <AlignRight className="h-4 w-4" />
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  className={cn("h-8 w-8", editor?.isActive({ textAlign: "justify" }) && "bg-secondary")}
                  onClick={() => editor?.chain().focus().setTextAlign("justify").run()}
                >
                  <AlignJustify className="h-4 w-4" />
                </Button>
              </div>

              <div className="flex items-center gap-1 rounded-md border border-border bg-background/60 p-1">
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  className={cn("h-8 w-8", editor?.isActive("link") && "bg-secondary")}
                  onClick={handleLink}
                >
                  <LinkIcon className="h-4 w-4" />
                </Button>
                <Button type="button" variant="ghost" size="icon" className="h-8 w-8" onClick={handleImage}>
                  <ImagePlus className="h-4 w-4" />
                </Button>
              </div>

              <div className="flex items-center gap-1 rounded-md border border-border bg-background/60 p-1">
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  className="h-8 w-8"
                  onClick={() => editor?.chain().focus().undo().run()}
                >
                  <Undo2 className="h-4 w-4" />
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  className="h-8 w-8"
                  onClick={() => editor?.chain().focus().redo().run()}
                >
                  <Redo2 className="h-4 w-4" />
                </Button>
              </div>
            </div>
          </div>
        </div>

        <div className="flex-1 bg-background px-4 py-8">
          <div className="mx-auto w-full max-w-4xl">
            <div className="rounded-2xl border border-border bg-white px-10 py-12 text-slate-900 shadow-xl">
              {isLoading ? (
                <div className="text-sm text-muted-foreground">Loading content...</div>
              ) : (
                <div className="relative text-base">
                  {showIdleCaret && <span className="editor-blink-caret" />}
                  <EditorContent editor={editor} className="prose prose-slate max-w-none focus:outline-none" />
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </AdminLayout>
  );
};

export default EntityContentEditorPage;
