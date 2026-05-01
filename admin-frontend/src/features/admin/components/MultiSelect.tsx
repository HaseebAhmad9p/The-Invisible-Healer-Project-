import { useMemo, useState } from "react";
import { Check, ChevronDown, X } from "lucide-react";
import { Badge } from "@/shared/components/ui/badge";
import { Command, CommandEmpty, CommandGroup, CommandInput, CommandItem, CommandList } from "@/shared/components/ui/command";
import { Popover, PopoverContent, PopoverTrigger } from "@/shared/components/ui/popover";
import { cn } from "../../../lib/utils";

export type MultiSelectOption = {
  id: string;
  label: string;
  description?: string;
};

type MultiSelectProps = {
  options: MultiSelectOption[];
  selected: string[];
  onChange: (nextSelected: string[]) => void;
  emptyLabel?: string;
};

const MultiSelect = ({ options, selected, onChange, emptyLabel = "No options available" }: MultiSelectProps) => {
  const [open, setOpen] = useState(false);
  const selectedSet = useMemo(() => new Set(selected), [selected]);
  const selectedOptions = useMemo(() => {
    const optionMap = new Map(options.map((option) => [option.id, option]));
    return selected.map((id) => optionMap.get(id)).filter(Boolean) as MultiSelectOption[];
  }, [options, selected]);

  if (options.length === 0) {
    return <p className="text-xs text-[hsl(var(--text-tertiary))]">{emptyLabel}</p>;
  }

  const toggle = (id: string, checked: boolean) => {
    if (checked) {
      if (!selectedSet.has(id)) {
        onChange([...selected, id]);
      }
      return;
    }
    onChange(selected.filter((value) => value !== id));
  };

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <button
          type="button"
          className={cn(
            "flex w-full min-h-[44px] items-center justify-between gap-3 rounded-[12px] border px-3 py-2 text-left",
            "border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface))] text-[hsl(var(--text-primary))]",
            "focus:outline-none focus:ring-2 focus:ring-[hsl(var(--brand-focus))] focus:ring-offset-2 focus:ring-offset-[hsl(var(--bg-app))]",
          )}
          aria-expanded={open}
        >
          <div className="flex flex-1 flex-wrap items-center gap-2">
            {selectedOptions.length === 0 ? (
              <span className="text-sm text-[hsl(var(--text-tertiary))]">Select options...</span>
            ) : (
              selectedOptions.map((option) => (
                <Badge key={option.id} variant="secondary" className="gap-1">
                  <span>{option.label}</span>
                  <button
                    type="button"
                    className="rounded-full p-0.5 text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text-primary))]"
                    onMouseDown={(event) => {
                      event.preventDefault();
                      event.stopPropagation();
                    }}
                    onClick={(event) => {
                      event.stopPropagation();
                      toggle(option.id, false);
                    }}
                    aria-label={`Remove ${option.label}`}
                  >
                    <X className="h-3 w-3" />
                  </button>
                </Badge>
              ))
            )}
          </div>
          <ChevronDown className="h-4 w-4 text-[hsl(var(--text-tertiary))]" />
        </button>
      </PopoverTrigger>
      <PopoverContent
        align="start"
        sideOffset={8}
        className="w-[--radix-popover-trigger-width] p-0 border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface))] shadow-[var(--shadow-elevated)]"
      >
        <Command>
          <CommandInput placeholder="Search..." className="text-[hsl(var(--text-primary))]" />
          <CommandList>
            <CommandEmpty>No results found.</CommandEmpty>
            <CommandGroup>
              {options.map((option) => {
                const isSelected = selectedSet.has(option.id);
                return (
                  <CommandItem
                    key={option.id}
                    value={`${option.label} ${option.description ?? ""}`}
                    onSelect={() => toggle(option.id, !isSelected)}
                    className="cursor-pointer"
                  >
                    <span
                      className={cn(
                        "mr-3 flex h-4 w-4 items-center justify-center rounded border",
                        isSelected
                          ? "border-[hsl(var(--brand-primary))] bg-[hsl(var(--brand-primary))] text-[hsl(var(--text-inverse))]"
                          : "border-[hsl(var(--border-subtle))] text-transparent",
                      )}
                    >
                      <Check className="h-3 w-3" />
                    </span>
                    <div className="flex flex-col">
                      <span className="text-sm text-[hsl(var(--text-primary))]">{option.label}</span>
                      {option.description && (
                        <span className="text-xs text-[hsl(var(--text-secondary))]">{option.description}</span>
                      )}
                    </div>
                  </CommandItem>
                );
              })}
            </CommandGroup>
          </CommandList>
        </Command>
      </PopoverContent>
    </Popover>
  );
};

export default MultiSelect;
