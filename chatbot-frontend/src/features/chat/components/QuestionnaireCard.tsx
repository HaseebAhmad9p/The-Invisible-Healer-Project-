import { useEffect, useMemo, useState } from "react";
import { Button } from "@/shared/components/ui/button";
import { Input } from "@/shared/components/ui/input";
import type { QuestionnaireResponse } from "../types";

type QuestionnaireCardProps = {
  data: QuestionnaireResponse;
  onAnswer: (answer: string) => void;
  disabled?: boolean;
};

const QuestionnaireCard = ({ data, onAnswer, disabled }: QuestionnaireCardProps) => {
  const { question, step, total, progress } = data;
  const [value, setValue] = useState("");

  useEffect(() => {
    setValue("");
  }, [question.qid]);

  const progressValue = useMemo(() => {
    const fallback = total > 0 ? step / total : 0;
    const raw = Number.isFinite(progress) ? progress : fallback;
    return Math.min(1, Math.max(0, raw));
  }, [progress, step, total]);

  const handleSend = () => {
    const trimmed = value.trim();
    if (!trimmed || disabled) return;
    if (question.type === "number") {
      const numeric = Number(trimmed);
      if (Number.isNaN(numeric)) return;
      if (question.min !== undefined && numeric < question.min) return;
      if (question.max !== undefined && numeric > question.max) return;
    }
    onAnswer(trimmed);
    setValue("");
  };

  return (
    <div className="rounded-[16px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] p-4 space-y-3">
      <div className="flex items-center justify-between text-xs text-muted-foreground">
        <span>Question {step} / {total}</span>
        <span>{Math.round(progressValue * 100)}%</span>
      </div>
      <div className="w-full h-2 rounded-full bg-muted/40 overflow-hidden">
        <div className="h-full bg-accent" style={{ width: `${progressValue * 100}%`, transition: "width 0.3s ease" }} />
      </div>
      <div className="text-sm font-medium text-foreground">{question.text}</div>

      {question.type === "yes_no" && (
        <div className="flex flex-wrap gap-3">
          {["Yes", "No"].map((option) => (
            <Button
              key={option}
              type="button"
              variant="outline"
              size="sm"
              onClick={() => onAnswer(option)}
              disabled={disabled}
            >
              {option}
            </Button>
          ))}
        </div>
      )}

      {question.type === "single_choice" && (
        <div className="flex flex-wrap gap-3">
          {(question.options ?? []).map((option) => (
            <Button
              key={option}
              type="button"
              variant="outline"
              size="sm"
              onClick={() => onAnswer(option)}
              disabled={disabled}
            >
              {option}
            </Button>
          ))}
        </div>
      )}

      {(question.type === "text" || question.type === "number") && (
        <div className="flex flex-col sm:flex-row gap-3">
          <Input
            type={question.type === "number" ? "number" : "text"}
            min={question.min}
            max={question.max}
            placeholder={question.type === "number" ? "Enter a number" : "Type your answer"}
            value={value}
            onChange={(event) => setValue(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") {
                event.preventDefault();
                handleSend();
              }
            }}
            disabled={disabled}
          />
          <Button type="button" onClick={handleSend} disabled={disabled || !value.trim()}>
            Send
          </Button>
        </div>
      )}
    </div>
  );
};

export default QuestionnaireCard;
