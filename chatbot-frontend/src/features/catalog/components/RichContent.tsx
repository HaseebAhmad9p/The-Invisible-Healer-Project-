import { cn } from "@/lib/utils";

export type RichContentProps = {
  html?: string | null;
  text?: string | null;
  className?: string;
};

const RichContent = ({ html, text, className }: RichContentProps) => {
  if (html && html.trim()) {
    return <div className={cn("rich-content", className)} dangerouslySetInnerHTML={{ __html: html }} />;
  }

  if (text && text.trim()) {
    return (
      <div className={cn("rich-content", className)}>
        <p className="whitespace-pre-line">{text}</p>
      </div>
    );
  }

  return null;
};

export default RichContent;
