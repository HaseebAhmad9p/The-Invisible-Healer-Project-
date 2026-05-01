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
import type { BlogPost } from "../types";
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

const BlogPostEditorPage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [post, setPost] = useState<BlogPost | null>(null);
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
      Placeholder.configure({ placeholder: "Start writing your notebook..." }),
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
    if (!id) return;

    const loadPost = async () => {
      setIsLoading(true);
      try {
        const data = await adminApi.getBlogPost(id);
        setPost(data);
      } catch (error) {
        console.error(error);
        toast(getErrorMessage(error, "Failed to load notebook"));
      } finally {
        setIsLoading(false);
      }
    };

    loadPost();
  }, [id]);

  useEffect(() => {
    if (!editor || !post) return;
    initialLoadRef.current = true;
    editor.commands.setContent(toEditorContent(post.content_md));
    setHasUnsavedChanges(false);
    setToolbarVersion((version) => version + 1);
    requestAnimationFrame(() => {
      initialLoadRef.current = false;
    });
  }, [editor, post]);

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
    if (!editor || !id || !post) return;
    setIsSaving(true);
    try {
      const content = editor.getHTML();
      await adminApi.updateBlogPost(id, {
        title: post.title,
        slug: post.slug,
        excerpt: post.excerpt ?? "",
        content_md: content,
        content_html: content,
        cover_image_url: post.cover_image_url ?? "",
        status: post.status,
        visibility: post.visibility,
        category_id: post.category_id ?? "",
        health_issue_ids: post.health_issue_ids ?? [],
        symptom_ids: post.symptom_ids ?? [],
        food_ids: post.food_ids ?? [],
        product_ids: post.product_ids ?? [],
        remedy_ids: post.remedy_ids ?? [],
        tags: post.tags ?? [],
        reading_time_minutes: post.reading_time_minutes,
        seo_title: post.seo_title ?? "",
        seo_description: post.seo_description ?? "",
        sources: post.sources ?? [],
        medical_disclaimer: post.medical_disclaimer,
        author_user_id: post.author_user_id ?? "",
        content_text: post.content_text,
        content_json: post.content_json,
      });
      setHasUnsavedChanges(false);
      toast("Content saved");
      navigate(`/blog-posts/${id}`);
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
    navigate(`/blog-posts/${id}`);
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

  if (!id) {
    return (
      <AdminLayout>
        <div className="flex items-center justify-center min-h-[60vh]">
          <p className="text-muted-foreground">No notebook selected.</p>
        </div>
      </AdminLayout>
    );
  }

  if (!isLoading && !post) {
    return (
      <AdminLayout>
        <div className="flex items-center justify-center min-h-[60vh]">
          <p className="text-muted-foreground">Notebook not found.</p>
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
                <p className="text-sm text-muted-foreground">Notebook</p>
                <h1 className="text-lg font-semibold text-foreground">
                  {post?.title || "Untitled notebook"}
                </h1>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <span className={cn("text-xs", hasUnsavedChanges ? "text-warning" : "text-muted-foreground")}>
                {hasUnsavedChanges ? "Unsaved changes" : "All changes saved"}
              </span>
              <Button onClick={handleSave} disabled={isSaving || isLoading}>
                {isSaving ? "Saving..." : "Save"}
              </Button>
            </div>
          </div>

          <div className="border-t border-border px-4 py-3">
            <div className="flex flex-wrap items-center gap-2">
              <Select value={headingValue} onValueChange={handleHeadingChange}>
                <SelectTrigger className="h-9 w-[150px]">
                  <SelectValue placeholder="Paragraph" />
                </SelectTrigger>
                <SelectContent>
                  {headingOptions.map((option) => (
                    <SelectItem key={option.value} value={option.value}>
                      {option.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>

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

export default BlogPostEditorPage;
