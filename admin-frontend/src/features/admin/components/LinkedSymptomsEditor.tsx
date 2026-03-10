import React, { useMemo } from "react";
import { ChevronDown, ChevronUp, X } from "lucide-react";
import { Button } from "@/shared/components/ui/button";
import { Input } from "@/shared/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/shared/components/ui/select";
import type { Symptom, SymptomLinkInfo } from "../types";

type LinkedSymptomsEditorProps = {
  symptoms: Symptom[];
  linkedSymptoms: SymptomLinkInfo[];
  onChange: (linked: SymptomLinkInfo[]) => void;
  showPriority?: boolean;
  renderExtraActions?: (link: SymptomLinkInfo, index: number) => React.ReactNode;
};

const LinkedSymptomsEditor = ({
  symptoms,
  linkedSymptoms,
  onChange,
  showPriority = true,
  renderExtraActions,
}: LinkedSymptomsEditorProps) => {
  const symptomMap = useMemo(
    () => new Map(symptoms.map((s) => [s.id, s.name])),
    [symptoms]
  );

  const availableSymptoms = useMemo(() => {
    const linkedIds = new Set(linkedSymptoms.map((l) => l.symptom_id));
    return symptoms.filter((s) => !linkedIds.has(s.id));
  }, [symptoms, linkedSymptoms]);

  const addSymptom = (symptomId: string) => {
    const newLink: SymptomLinkInfo = {
      symptom_id: symptomId,
      priority: linkedSymptoms.length + 1,
    };
    onChange([...linkedSymptoms, newLink]);
  };

  const removeSymptom = (index: number) => {
    const updated = linkedSymptoms.filter((_, i) => i !== index);
    // Re-index priorities
    onChange(updated.map((link, i) => ({ ...link, priority: i + 1 })));
  };

  const updatePriority = (index: number, priority: number) => {
    onChange(
      linkedSymptoms.map((link, i) =>
        i === index ? { ...link, priority } : link
      )
    );
  };

  const moveSymptom = (index: number, direction: number) => {
    const newLinked = [...linkedSymptoms];
    const targetIndex = index + direction;
    if (targetIndex < 0 || targetIndex >= newLinked.length) return;

    const [item] = newLinked.splice(index, 1);
    newLinked.splice(targetIndex, 0, item);

    // Re-index priorities
    onChange(newLinked.map((link, i) => ({ ...link, priority: i + 1 })));
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h4 className="text-[18px] font-semibold text-[hsl(var(--text-primary))]">
            Linked Symptoms
          </h4>
          <p className="text-xs text-[hsl(var(--text-tertiary))]">
            Select symptoms this entity applies to.
          </p>
        </div>
      </div>

      {/* Add symptom dropdown */}
      <div className="flex items-center gap-2">
        <Select
          value=""
          onValueChange={(value) => {
            if (value) addSymptom(value);
          }}
        >
          <SelectTrigger className="h-10 flex-1 max-w-md">
            <SelectValue placeholder="Add a symptom..." />
          </SelectTrigger>
          <SelectContent>
            {availableSymptoms.length === 0 ? (
              <div className="px-2 py-1 text-sm text-[hsl(var(--text-tertiary))]">
                No more symptoms available
              </div>
            ) : (
              availableSymptoms.map((symptom) => (
                <SelectItem key={symptom.id} value={symptom.id}>
                  {symptom.name}
                </SelectItem>
              ))
            )}
          </SelectContent>
        </Select>
      </div>

      {/* Linked symptoms list */}
      {linkedSymptoms.length === 0 ? (
        <p className="text-sm text-[hsl(var(--text-tertiary))] italic">
          No symptoms linked yet.
        </p>
      ) : (
        <div className="space-y-2">
          {linkedSymptoms.map((link, index) => (
            <div
              key={link.symptom_id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] px-3 py-2"
            >
              <div className="flex-1 min-w-[200px]">
                <p className="text-sm text-[hsl(var(--text-primary))]">
                  {symptomMap.get(link.symptom_id) ?? link.symptom_id}
                </p>
                {showPriority && (
                  <p className="text-xs text-[hsl(var(--text-tertiary))]">
                    Priority {link.priority ?? index + 1}
                  </p>
                )}
              </div>

              <div className="flex items-center gap-2">
                {showPriority && (
                  <Input
                    type="number"
                    min={1}
                    value={link.priority ?? index + 1}
                    onChange={(e) =>
                      updatePriority(index, parseInt(e.target.value, 10) || 1)
                    }
                    className="w-16 h-8 text-center"
                  />
                )}
                <Button
                  size="icon"
                  variant="outline"
                  onClick={() => moveSymptom(index, -1)}
                  disabled={index === 0}
                  aria-label="Move up"
                  className="h-8 w-8"
                >
                  <ChevronUp className="w-4 h-4" />
                </Button>
                <Button
                  size="icon"
                  variant="outline"
                  onClick={() => moveSymptom(index, 1)}
                  disabled={index === linkedSymptoms.length - 1}
                  aria-label="Move down"
                  className="h-8 w-8"
                >
                  <ChevronDown className="w-4 h-4" />
                </Button>
                <Button
                  size="icon"
                  variant="destructive"
                  onClick={() => removeSymptom(index)}
                  aria-label="Remove"
                  className="h-8 w-8"
                >
                  <X className="w-4 h-4" />
                </Button>
                {renderExtraActions?.(link, index)}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default LinkedSymptomsEditor;
