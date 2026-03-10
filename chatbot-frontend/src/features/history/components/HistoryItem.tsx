import type { HistoryEntry } from "@/shared/types/api";

type HistoryItemProps = {
  entry: HistoryEntry;
};

const HistoryItem = ({ entry }: HistoryItemProps) => (
  <div className="p-3 rounded-[16px] bg-muted/40 hover:bg-[hsl(var(--surface-600))] transition-colors duration-200">
    <p className="font-medium">{entry.title}</p>
    <p className="text-xs text-muted-foreground">{entry.time}</p>
  </div>
);

export default HistoryItem;
