import type { HistoryEntry } from "@/shared/types/api";
import HistoryItem from "./HistoryItem";

type HistoryListProps = {
  entries: HistoryEntry[];
  title?: string;
  className?: string;
};

const HistoryList = ({ entries, title = "History", className }: HistoryListProps) => (
  <div className={`card-premium p-4 ${className ?? ""}`}>
    <h3 className="font-heading font-semibold mb-3">{title}</h3>
    <div className="space-y-3">
      {entries.map((entry) => (
        <HistoryItem key={entry.id} entry={entry} />
      ))}
    </div>
  </div>
);

export default HistoryList;
