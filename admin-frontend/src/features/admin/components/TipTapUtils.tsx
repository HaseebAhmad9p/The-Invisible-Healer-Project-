import { useState } from "react";
import { EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import TipTapUnderline from "@tiptap/extension-underline";
import TipTapLink from "@tiptap/extension-link";
import TipTapImage from "@tiptap/extension-image";
import TextAlign from "@tiptap/extension-text-align";
import Placeholder from "@tiptap/extension-placeholder";
import {
  Bold,
  ChevronDown,
  ChevronRight,
  Italic,
  List,
  ListOrdered,
  Underline as UnderlineIcon,
} from "lucide-react";

export const TIPTAP_EXTENSIONS = [
  StarterKit,
  TipTapUnderline,
  TipTapLink.configure({ openOnClick: false }),
  TipTapImage.configure({ allowBase64: true }),
  TextAlign.configure({ types: ["heading", "paragraph"] }),
  Placeholder.configure({ placeholder: "Write documentation here..." }),
];

export const stripHtml = (value: string) =>
  value.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();

/** Minimal toolbar for the TipTap editor inside dialogs */
export const MiniToolbar = ({ editor }: { editor: ReturnType<typeof useEditor> }) => {
  if (!editor) return null;
  return (
    <div className="flex items-center gap-1 border-b border-[hsl(var(--stroke-200))] px-2 py-1">
      <button type="button" className={`p-1.5 rounded ${editor.isActive("bold") ? "bg-[hsl(var(--surface-500))]" : ""}`} onClick={() => editor.chain().focus().toggleBold().run()}>
        <Bold className="h-4 w-4" />
      </button>
      <button type="button" className={`p-1.5 rounded ${editor.isActive("italic") ? "bg-[hsl(var(--surface-500))]" : ""}`} onClick={() => editor.chain().focus().toggleItalic().run()}>
        <Italic className="h-4 w-4" />
      </button>
      <button type="button" className={`p-1.5 rounded ${editor.isActive("underline") ? "bg-[hsl(var(--surface-500))]" : ""}`} onClick={() => editor.chain().focus().toggleUnderline().run()}>
        <UnderlineIcon className="h-4 w-4" />
      </button>
      <button type="button" className={`p-1.5 rounded ${editor.isActive("bulletList") ? "bg-[hsl(var(--surface-500))]" : ""}`} onClick={() => editor.chain().focus().toggleBulletList().run()}>
        <List className="h-4 w-4" />
      </button>
      <button type="button" className={`p-1.5 rounded ${editor.isActive("orderedList") ? "bg-[hsl(var(--surface-500))]" : ""}`} onClick={() => editor.chain().focus().toggleOrderedList().run()}>
        <ListOrdered className="h-4 w-4" />
      </button>
    </div>
  );
};

/** Single ingredient editor — isolated component so useEditor hook is called per-instance */
export const IngredientEditor = ({
  ingredient,
  amount,
  initialHtml,
  onUpdate,
}: {
  ingredient: string;
  amount: string;
  initialHtml: string;
  onUpdate: (html: string, text: string) => void;
}) => {
  const [collapsed, setCollapsed] = useState(!initialHtml);

  const editor = useEditor({
    extensions: TIPTAP_EXTENSIONS,
    content: initialHtml || "",
    onUpdate: ({ editor: e }) => {
      const html = e.getHTML();
      onUpdate(html, stripHtml(html));
    },
  });

  return (
    <div className="rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] overflow-hidden">
      <button
        type="button"
        className="flex w-full items-center gap-2 px-3 py-2 text-sm font-medium text-[hsl(var(--text-primary))] hover:bg-[hsl(var(--surface-600))] transition-colors"
        onClick={() => setCollapsed((c) => !c)}
      >
        {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        <span>{ingredient}</span>
        {amount ? (
          <span className="text-xs text-[hsl(var(--text-tertiary))]">({amount})</span>
        ) : null}
      </button>
      {!collapsed && (
        <>
          <MiniToolbar editor={editor} />
          <EditorContent
            editor={editor}
            className="prose prose-sm max-w-none p-3 min-h-[120px] focus-within:outline-none [&_.tiptap]:outline-none [&_.tiptap]:min-h-[100px]"
          />
        </>
      )}
    </div>
  );
};
