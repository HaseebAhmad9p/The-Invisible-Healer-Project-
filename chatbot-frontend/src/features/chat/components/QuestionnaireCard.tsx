import { useEffect, useMemo, useState } from "react";
import { Sparkles } from "lucide-react";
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
    <div className="qa-message qa-message-assistant qa-questionnaire">
      <div className="qa-message-layout">
      <span className="qa-message-avatar qa-assistant-avatar"><Sparkles aria-hidden="true" /></span>
      <div className="qa-message-content">
      <div className="qa-assistant-heading"><span>The Invisible Healer</span></div>
      <div className="qa-question-meta">
        <span>Question {step} / {total}</span>
        <span>{Math.round(progressValue * 100)}%</span>
      </div>
      <div className="qa-question-progress" role="progressbar" aria-label="Interview progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(progressValue * 100)}>
        <div style={{ width: `${progressValue * 100}%` }} />
      </div>
      <p className="qa-question-text">{question.text}</p>

      {question.type === "yes_no" && (
        <div className="qa-answer-options">
          {["Yes", "No"].map((option) => (
            <Button
              key={option}
              type="button"
              variant="outline"
              size="sm"
              className="qa-answer-chip"
              onClick={() => onAnswer(option)}
              disabled={disabled}
            >
              {option}
            </Button>
          ))}
        </div>
      )}

      {question.type === "single_choice" && (
        <div className="qa-answer-options">
          {(question.options ?? []).map((option) => (
            <Button
              key={option}
              type="button"
              variant="outline"
              size="sm"
              className="qa-answer-chip"
              onClick={() => onAnswer(option)}
              disabled={disabled}
            >
              {option}
            </Button>
          ))}
        </div>
      )}

      {(question.type === "text" || question.type === "number") && (
        <div className="qa-question-input">
          <Input
            aria-label={question.text}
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
          <Button className="qa-answer-chip" type="button" onClick={handleSend} disabled={disabled || !value.trim()}>
            Send
          </Button>
        </div>
      )}
      </div>
      </div>
    </div>
  );
};

export default QuestionnaireCard;
