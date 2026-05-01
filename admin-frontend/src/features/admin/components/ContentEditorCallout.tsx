import { Button } from "@/shared/components/ui/button";

interface ContentEditorCalloutProps {
  label?: string;
  hasContent: boolean;
  onWrite: () => void;
}

const ContentEditorCallout = ({ label = "Detailed content", hasContent, onWrite }: ContentEditorCalloutProps) => {
  return (
    <div className="rounded-2xl border border-border bg-background/60 p-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-sm font-semibold text-foreground">{label}</p>
          <p className="text-xs text-muted-foreground">
            {hasContent ? "Content added" : "No content yet. Write the detailed entry."}
          </p>
        </div>
        <Button type="button" variant="outline" onClick={onWrite}>
          Write content
        </Button>
      </div>
    </div>
  );
};

export default ContentEditorCallout;
