import { useEffect, useMemo, useRef, useState } from "react";
import {
  ArrowDown,
  ArrowUp,
  ClipboardList,
  GitBranch,
  ListChecks,
  Plus,
  Trash2,
} from "lucide-react";
import type {
  EmbeddedQuestion,
  Product,
  QuestionAnswerLogicOperator,
  QuestionAnswerLogicRule,
  QuestionFlowDecision,
  QuestionProductDecision,
  QuestionType,
} from "../types";
import { Badge } from "@/shared/components/ui/badge";
import { Button } from "@/shared/components/ui/button";
import { Input } from "@/shared/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/shared/components/ui/select";
import { Switch } from "@/shared/components/ui/switch";
import { Textarea } from "@/shared/components/ui/textarea";

type BranchKey = "on_yes" | "on_no";

type HealthIssueQuestionsWorkspaceProps = {
  healthIssueName: string;
  initialQuestions: EmbeddedQuestion[];
  products: Product[];
  onSave: (questions: EmbeddedQuestion[]) => void;
  onClose: () => void;
};

export const QUESTION_TYPES: { value: QuestionType; label: string }[] = [
  { value: "yes_no", label: "Yes / No" },
  { value: "single_choice", label: "Single choice" },
  { value: "multi_choice", label: "Multi choice" },
  { value: "scale_1_5", label: "Scale 1-5" },
  { value: "scale_1_10", label: "Scale 1-10" },
  { value: "duration", label: "Duration" },
  { value: "numeric", label: "Numeric" },
  { value: "free_text", label: "Free text" },
];

const QUESTION_TYPE_LABELS: Record<QuestionType, string> = QUESTION_TYPES.reduce(
  (accumulator, item) => {
    accumulator[item.value] = item.label;
    return accumulator;
  },
  {} as Record<QuestionType, string>,
);

type QuestionTypeMeta = {
  label: string;
  category: string;
  description: string;
  promptHint: string;
  setupHint: string;
  answerHint: string;
};

const QUESTION_TYPE_META: Record<QuestionType, QuestionTypeMeta> = {
  yes_no: {
    label: "Yes / No",
    category: "Branching",
    description: "Simple binary question for confirmations, rule-in checks, or decisions that change the next step.",
    promptHint: "Use when the user can clearly answer with yes or no.",
    setupHint: "This type unlocks answer logic below so each reply can continue, stop, jump, or trigger products.",
    answerHint: "The user replies with either Yes or No.",
  },
  single_choice: {
    label: "Single choice",
    category: "Choices",
    description: "User picks one answer from a short list of options.",
    promptHint: "Use when only one answer should be selected.",
    setupHint: "Add one option per line. Users will only be able to choose one.",
    answerHint: "The user selects one value from your list.",
  },
  multi_choice: {
    label: "Multi choice",
    category: "Choices",
    description: "User can select more than one answer from the list.",
    promptHint: "Use when several answers can be true at the same time.",
    setupHint: "Add one option per line. Users will be able to choose multiple matches.",
    answerHint: "The user selects one or more values from your list.",
  },
  scale_1_5: {
    label: "Scale 1-5",
    category: "Scale",
    description: "Short rating scale from 1 to 5 for quick severity or intensity checks.",
    promptHint: "Use when five rating steps are enough.",
    setupHint: "No extra options are needed. The response scale is fixed from 1 to 5.",
    answerHint: "The user answers with a number from 1 to 5.",
  },
  scale_1_10: {
    label: "Scale 1-10",
    category: "Scale",
    description: "Detailed rating scale from 1 to 10 for pain, intensity, or confidence.",
    promptHint: "Use when you want a more detailed numeric rating.",
    setupHint: "No extra options are needed. The response scale is fixed from 1 to 10.",
    answerHint: "The user answers with a number from 1 to 10.",
  },
  duration: {
    label: "Duration",
    category: "Time",
    description: "Numeric duration with a clear time unit such as hours, days, or weeks.",
    promptHint: "Use when you need to know how long something has been happening.",
    setupHint: "Set the time units so the answer stays consistent and easy to read.",
    answerHint: "The user enters a duration like 3 days or 2 weeks.",
  },
  numeric: {
    label: "Numeric",
    category: "Number",
    description: "A measurable number with an optional unit like mg, tablets, or episodes.",
    promptHint: "Use for counts, amounts, or frequencies.",
    setupHint: "Set the unit so the number has context, such as tablets, mg, or times per day.",
    answerHint: "The user enters a number, optionally with the unit you define.",
  },
  free_text: {
    label: "Free text",
    category: "Open text",
    description: "Open answer in the user's own words when a list or scale is too limiting.",
    promptHint: "Use when the answer cannot be captured cleanly as a choice or number.",
    setupHint: "Keep the question focused so the written response stays short and useful.",
    answerHint: "The user types a short written response.",
  },
};

const CHOICE_TYPES = new Set<QuestionType>(["single_choice", "multi_choice"]);
const UNIT_TYPES = new Set<QuestionType>(["duration", "numeric"]);
const NUMERIC_LOGIC_TYPES = new Set<QuestionType>(["scale_1_5", "scale_1_10", "duration", "numeric"]);
const NEXT_STEP_CONTINUE_VALUE = "__continue_in_order";
const NEXT_STEP_STOP_VALUE = "__stop_remaining_questions";

const LOGIC_OPERATOR_OPTIONS: Record<
  Exclude<QuestionType, "yes_no">,
  { value: QuestionAnswerLogicOperator; label: string }[]
> = {
  single_choice: [{ value: "equals", label: "Equals" }],
  multi_choice: [{ value: "contains", label: "Contains option" }],
  scale_1_5: [
    { value: "equals", label: "Equals" },
    { value: "greater_than", label: "Greater than" },
    { value: "greater_than_or_equal", label: "Greater than or equal" },
    { value: "less_than", label: "Less than" },
    { value: "less_than_or_equal", label: "Less than or equal" },
    { value: "between", label: "Between" },
  ],
  scale_1_10: [
    { value: "equals", label: "Equals" },
    { value: "greater_than", label: "Greater than" },
    { value: "greater_than_or_equal", label: "Greater than or equal" },
    { value: "less_than", label: "Less than" },
    { value: "less_than_or_equal", label: "Less than or equal" },
    { value: "between", label: "Between" },
  ],
  duration: [
    { value: "equals", label: "Equals" },
    { value: "greater_than", label: "Greater than" },
    { value: "greater_than_or_equal", label: "Greater than or equal" },
    { value: "less_than", label: "Less than" },
    { value: "less_than_or_equal", label: "Less than or equal" },
    { value: "between", label: "Between" },
  ],
  numeric: [
    { value: "equals", label: "Equals" },
    { value: "greater_than", label: "Greater than" },
    { value: "greater_than_or_equal", label: "Greater than or equal" },
    { value: "less_than", label: "Less than" },
    { value: "less_than_or_equal", label: "Less than or equal" },
    { value: "between", label: "Between" },
  ],
  free_text: [
    { value: "contains", label: "Contains" },
    { value: "equals", label: "Equals" },
  ],
};

const parseQuestionOptions = (value: string) =>
  value
    .split(/[\n,]+/)
    .map((item) => item.trim())
    .filter(Boolean);

const normalizeQuestionProductDecisions = (
  products?: QuestionProductDecision[],
): QuestionProductDecision[] => {
  if (!Array.isArray(products)) return [];
  return products
    .map((product) => ({
      product_id: String(product.product_id ?? "").trim(),
      dosage: String(product.dosage ?? "").trim() || undefined,
      reason: String(product.reason ?? "").trim() || undefined,
    }))
    .filter((product) => product.product_id);
};

const normalizeQuestionFlowDecision = (
  decision?: QuestionFlowDecision,
  idMap?: Map<string, string>,
): QuestionFlowDecision | undefined => {
  if (!decision) return undefined;

  const products = normalizeQuestionProductDecisions(decision.products);
  const stopQuestions = decision.stop_questions ? true : undefined;
  const askNext = stopQuestions ? false : undefined;
  const rawNextQuestionId = String(decision.next_question_id ?? "").trim();
  const mappedNextQuestionId = rawNextQuestionId
    ? idMap?.get(rawNextQuestionId) ?? rawNextQuestionId
    : undefined;

  if (!products.length && askNext === undefined && !stopQuestions && !mappedNextQuestionId) {
    return undefined;
  }

  return {
    products: products.length ? products : undefined,
    ask_next: askNext,
    stop_questions: stopQuestions,
    next_question_id: mappedNextQuestionId,
  };
};

const normalizeQuestionAnswerLogic = (
  rules?: QuestionAnswerLogicRule[],
  idMap?: Map<string, string>,
): QuestionAnswerLogicRule[] => {
  if (!Array.isArray(rules)) return [];

  return rules
    .map((rule, index): QuestionAnswerLogicRule | null => {
      const decision = normalizeQuestionFlowDecision(rule.decision, idMap);
      const operator = String(rule.operator ?? "").trim() as QuestionAnswerLogicOperator;
      const value = String(rule.value ?? "").trim() || undefined;
      const valueTo = String(rule.value_to ?? "").trim() || undefined;
      const id = String(rule.id ?? "").trim() || `rule_${index + 1}`;

      if (!decision && !value && !valueTo) {
        return null;
      }

      return {
        id,
        operator,
        value,
        value_to: valueTo,
        decision,
      } satisfies QuestionAnswerLogicRule;
    })
    .filter((rule): rule is QuestionAnswerLogicRule => Boolean(rule));
};

const createAnswerLogicRuleId = () => `rule_${Math.random().toString(36).slice(2, 10)}`;

const getLogicOperatorsForType = (type: QuestionType) => {
  if (type === "yes_no") return [];
  return LOGIC_OPERATOR_OPTIONS[type];
};

const createEmptyAnswerLogicRule = (questionType: QuestionType): QuestionAnswerLogicRule => ({
  id: createAnswerLogicRuleId(),
  operator: getLogicOperatorsForType(questionType)[0]?.value ?? "equals",
  value: undefined,
  value_to: undefined,
  decision: {},
});

const getNextStepSelectValue = (decision?: QuestionFlowDecision) => {
  if (decision?.next_question_id) {
    return decision.next_question_id;
  }

  if (decision?.stop_questions || decision?.ask_next === false) {
    return NEXT_STEP_STOP_VALUE;
  }

  return NEXT_STEP_CONTINUE_VALUE;
};

export const createEmptyQuestion = (index: number): EmbeddedQuestion => ({
  id: `q${index + 1}`,
  text: "",
  type: "yes_no",
  options: [],
  required: true,
  order: index + 1,
});

export const normalizeQuestions = (questions: EmbeddedQuestion[]): EmbeddedQuestion[] => {
  const idMap = new Map<string, string>();

  questions.forEach((question, index) => {
    const currentId = String(question.id ?? "").trim();
    const nextId = `q${index + 1}`;
    if (currentId) {
      idMap.set(currentId, nextId);
    }
  });

  return questions.map((question, index) => ({
    ...question,
    id: `q${index + 1}`,
    order: index + 1,
    on_yes: normalizeQuestionFlowDecision(question.on_yes, idMap),
    on_no: normalizeQuestionFlowDecision(question.on_no, idMap),
    answer_logic: normalizeQuestionAnswerLogic(question.answer_logic, idMap),
  }));
};

const getQuestionTypeLabel = (type: QuestionType) => QUESTION_TYPE_LABELS[type] ?? type;
const getQuestionTypeMeta = (type: QuestionType) => QUESTION_TYPE_META[type];

const getQuestionTypeChangePatch = (
  question: EmbeddedQuestion,
  nextType: QuestionType,
) => {
  const isSameType = question.type === nextType;

  return {
    type: nextType,
    options: CHOICE_TYPES.has(nextType) ? question.options ?? [] : [],
    units: UNIT_TYPES.has(nextType) ? question.units : undefined,
    on_yes: nextType === "yes_no" ? question.on_yes : undefined,
    on_no: nextType === "yes_no" ? question.on_no : undefined,
    answer_logic: nextType === "yes_no" ? [] : isSameType ? question.answer_logic ?? [] : [],
  };
};

const getQuestionTitle = (question: EmbeddedQuestion, index: number) => {
  const text = question.text.trim();
  if (!text) return `Question ${index + 1}`;
  if (text.length <= 72) return text;
  return `${text.slice(0, 69)}...`;
};

const countQuestionProductActions = (question: EmbeddedQuestion) =>
  (question.on_yes?.products?.length ?? 0) +
  (question.on_no?.products?.length ?? 0) +
  (question.answer_logic ?? []).reduce(
    (total, rule) => total + (rule.decision?.products?.length ?? 0),
    0,
  );

const countQuestionJumpTargets = (question: EmbeddedQuestion) =>
  [
    question.on_yes?.next_question_id,
    question.on_no?.next_question_id,
    ...(question.answer_logic ?? []).map((rule) => rule.decision?.next_question_id),
  ].filter(Boolean).length;

const countBranchProducts = (questions: EmbeddedQuestion[]) =>
  questions.reduce((total, question) => {
    return total + countQuestionProductActions(question);
  }, 0);

const getQuestionResponseSummary = (question: EmbeddedQuestion) => {
  switch (question.type) {
    case "yes_no":
      return "User chooses Yes or No.";
    case "single_choice":
      return "User picks one option.";
    case "multi_choice":
      return "User can pick multiple options.";
    case "scale_1_5":
      return "User picks a number from 1 to 5.";
    case "scale_1_10":
      return "User picks a number from 1 to 10.";
    case "duration":
      return `User enters a duration in ${question.units || "your chosen units"}.`;
    case "numeric":
      return `User enters a number in ${question.units || "your chosen units"}.`;
    default:
      return "User types a short written response.";
  }
};

const getQuestionSetupSummary = (question: EmbeddedQuestion) => {
  switch (question.type) {
    case "yes_no":
      return "Answer logic is available below.";
    case "single_choice":
      return `${question.options?.length ?? 0} options. ${(question.answer_logic?.length ?? 0) || 0} rules.`;
    case "multi_choice":
      return `${question.options?.length ?? 0} options. ${(question.answer_logic?.length ?? 0) || 0} rules.`;
    case "scale_1_5":
      return `Fixed 1 to 5 rating scale. ${question.answer_logic?.length ?? 0} rules.`;
    case "scale_1_10":
      return `Fixed 1 to 10 rating scale. ${question.answer_logic?.length ?? 0} rules.`;
    case "duration":
      return `Units: ${question.units || "not set yet"}. ${question.answer_logic?.length ?? 0} rules.`;
    case "numeric":
      return `Units: ${question.units || "not set yet"}. ${question.answer_logic?.length ?? 0} rules.`;
    default:
      return `${question.answer_logic?.length ?? 0} rules configured.`;
  }
};

const getUnitPresets = (type: QuestionType) => {
  if (type === "duration") {
    return ["hours", "days", "weeks", "months"];
  }

  if (type === "numeric") {
    return ["mg", "tablets", "times per day", "episodes"];
  }

  return [];
};

const QuestionAnswerPreview = ({ question }: { question: EmbeddedQuestion }) => {
  if (question.type === "yes_no") {
    return (
      <div className="flex flex-wrap gap-2">
        <span className="rounded-full border border-[hsl(var(--success) / 0.3)] bg-[hsl(var(--success) / 0.16)] px-3 py-1 text-xs font-medium text-[hsl(var(--success))]">
          Yes
        </span>
        <span className="rounded-full border border-[hsl(var(--warning) / 0.3)] bg-[hsl(var(--warning) / 0.12)] px-3 py-1 text-xs font-medium text-[hsl(var(--warning))]">
          No
        </span>
      </div>
    );
  }

  if (question.type === "single_choice" || question.type === "multi_choice") {
    const options = question.options?.length ? question.options : ["Option 1", "Option 2"];
    const isMultiChoice = question.type === "multi_choice";
    return (
      <div className="space-y-2">
        {options.slice(0, 4).map((option, index) => (
          <div
            key={`${question.id}-preview-${index}`}
            className="flex items-center gap-3 rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] px-3 py-2 text-xs text-[hsl(var(--text-secondary))]"
          >
            <span
              className={`inline-flex h-4 w-4 shrink-0 border border-[hsl(var(--stroke-200))] ${
                isMultiChoice ? "rounded-[4px]" : "rounded-full"
              }`}
            />
            {option}
          </div>
        ))}
      </div>
    );
  }

  if (question.type === "scale_1_5" || question.type === "scale_1_10") {
    const max = question.type === "scale_1_5" ? 5 : 10;
    return (
      <div className="space-y-3">
        <div className="flex items-center justify-between text-[11px] uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
          <span>Low</span>
          <span>High</span>
        </div>
        <div className="flex flex-wrap gap-2">
          {Array.from({ length: max }, (_, index) => (
            <span
              key={`${question.id}-scale-${index + 1}`}
              className="flex h-9 w-9 items-center justify-center rounded-full border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] text-xs font-medium text-[hsl(var(--text-secondary))]"
            >
              {index + 1}
            </span>
          ))}
        </div>
      </div>
    );
  }

  if (question.type === "duration") {
    return (
      <div className="rounded-[14px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] px-4 py-3">
        <div className="flex items-center gap-3 text-sm text-[hsl(var(--text-primary))]">
          <span className="font-semibold">5</span>
          <span className="rounded-full border border-[hsl(var(--stroke-200))] px-2.5 py-1 text-xs text-[hsl(var(--text-secondary))]">
            {question.units || "days"}
          </span>
        </div>
        <p className="mt-2 text-xs text-[hsl(var(--text-tertiary))]">Example duration answer</p>
      </div>
    );
  }

  if (question.type === "numeric") {
    return (
      <div className="rounded-[14px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] px-4 py-3">
        <div className="flex items-center gap-3 text-sm text-[hsl(var(--text-primary))]">
          <span className="font-semibold">7</span>
          <span className="rounded-full border border-[hsl(var(--stroke-200))] px-2.5 py-1 text-xs text-[hsl(var(--text-secondary))]">
            {question.units || "units"}
          </span>
        </div>
        <p className="mt-2 text-xs text-[hsl(var(--text-tertiary))]">Example numeric answer</p>
      </div>
    );
  }

  return (
    <div className="rounded-[14px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] p-3">
      <div className="min-h-[76px] rounded-[10px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] px-3 py-3 text-xs leading-5 text-[hsl(var(--text-tertiary))]">
        User can type a short written answer here.
      </div>
    </div>
  );
};

type QuestionTypeSelectorProps = {
  question: EmbeddedQuestion;
  index: number;
  onUpdateQuestion: (index: number, patch: Partial<EmbeddedQuestion>) => void;
};

const QuestionTypeSelector = ({ question, index, onUpdateQuestion }: QuestionTypeSelectorProps) => {
  const currentType = getQuestionTypeMeta(question.type);

  return (
    <div className="rounded-[22px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-900) / 0.35)] p-4">
      <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <p className="text-sm font-semibold text-[hsl(var(--text-primary))]">Question type</p>
          <p className="mt-1 text-sm text-[hsl(var(--text-secondary))]">{currentType.description}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="outline">{currentType.category}</Badge>
          <Badge variant="warning">{currentType.label}</Badge>
        </div>
      </div>

      <div className="mt-4 grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        {QUESTION_TYPES.map((type) => {
          const meta = getQuestionTypeMeta(type.value);
          const isActive = question.type === type.value;

          return (
            <button
              key={type.value}
              type="button"
              aria-pressed={isActive}
              onClick={() => onUpdateQuestion(index, getQuestionTypeChangePatch(question, type.value))}
              className={`rounded-[18px] border p-4 text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[hsl(var(--brand-focus))] focus-visible:ring-offset-2 focus-visible:ring-offset-[hsl(var(--bg-app))] ${
                isActive
                  ? "border-[hsl(var(--brand-primary) / 0.45)] bg-[hsl(var(--brand-primary) / 0.08)]"
                  : "border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] hover:bg-[hsl(var(--surface-700))]"
              }`}
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-sm font-semibold text-[hsl(var(--text-primary))]">{type.label}</p>
                  <p className="mt-1 text-[11px] uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
                    {meta.category}
                  </p>
                </div>
                {isActive && <Badge variant="success">Selected</Badge>}
              </div>
              <p className="mt-3 text-sm leading-6 text-[hsl(var(--text-secondary))]">{meta.promptHint}</p>
            </button>
          );
        })}
      </div>
    </div>
  );
};

type QuestionTypeSetupProps = {
  question: EmbeddedQuestion;
  index: number;
  onUpdateQuestion: (index: number, patch: Partial<EmbeddedQuestion>) => void;
};

const QuestionTypeSetup = ({ question, index, onUpdateQuestion }: QuestionTypeSetupProps) => {
  const meta = getQuestionTypeMeta(question.type);
  const optionCount = question.options?.length ?? 0;
  const unitPresets = getUnitPresets(question.type);

  let statusLabel = "Ready";
  if (question.type === "yes_no") {
    statusLabel = "Branching available";
  } else if (CHOICE_TYPES.has(question.type)) {
    statusLabel = `${optionCount} option${optionCount === 1 ? "" : "s"}`;
  } else if (question.type === "duration" || question.type === "numeric") {
    statusLabel = question.units ? `Units: ${question.units}` : "Units needed";
  } else if (question.type === "free_text") {
    statusLabel = "Open answer";
  } else {
    statusLabel = "Fixed scale";
  }

  return (
    <div className="rounded-[22px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-900) / 0.35)] p-4">
      <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <p className="text-sm font-semibold text-[hsl(var(--text-primary))]">Type setup</p>
          <p className="mt-1 text-sm text-[hsl(var(--text-secondary))]">{meta.setupHint}</p>
        </div>
        <Badge variant="outline">{statusLabel}</Badge>
      </div>

      {question.type === "yes_no" && (
        <div className="mt-4 grid gap-4 lg:grid-cols-2">
          <div className="rounded-[18px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] p-4">
            <p className="text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
              Answer choices
            </p>
            <div className="mt-3 flex flex-wrap gap-2">
              <Badge variant="success">Yes</Badge>
              <Badge variant="warning">No</Badge>
            </div>
          </div>
          <div className="rounded-[18px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] p-4">
            <p className="text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
              What happens next
            </p>
            <p className="mt-3 text-sm leading-6 text-[hsl(var(--text-secondary))]">
              Use the Answer Logic section below to decide what happens after Yes and after No.
            </p>
          </div>
        </div>
      )}

      {CHOICE_TYPES.has(question.type) && (
        <div className="mt-4 grid gap-4 xl:grid-cols-[minmax(0,1fr)_280px]">
          <div>
            <label className="block text-sm font-medium text-[hsl(var(--text-primary))]">Answer options</label>
            <Textarea
              value={(question.options || []).join("\n")}
              onChange={(event) =>
                onUpdateQuestion(index, { options: parseQuestionOptions(event.target.value) })
              }
              className="mt-2 min-h-[130px] bg-[hsl(var(--surface-700))]"
              placeholder={"Mild\nModerate\nSevere"}
            />
          </div>

          <div className="rounded-[18px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] p-4">
            <p className="text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
              Selection behavior
            </p>
            <p className="mt-3 text-sm leading-6 text-[hsl(var(--text-secondary))]">
              {question.type === "single_choice"
                ? "Users can choose one answer only."
                : "Users can choose every option that matches."}
            </p>
            <div className="mt-4 space-y-2">
              {(question.options?.length ? question.options : ["Option 1", "Option 2", "Option 3"])
                .slice(0, 4)
                .map((option, optionIndex) => (
                  <div
                    key={`${question.id}-option-setup-${optionIndex}`}
                    className="flex items-center gap-3 rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] px-3 py-2 text-sm text-[hsl(var(--text-secondary))]"
                  >
                    <span
                      className={`inline-flex h-4 w-4 shrink-0 border border-[hsl(var(--stroke-200))] ${
                        question.type === "multi_choice" ? "rounded-[4px]" : "rounded-full"
                      }`}
                    />
                    {option}
                  </div>
                ))}
            </div>
          </div>
        </div>
      )}

      {(question.type === "scale_1_5" || question.type === "scale_1_10") && (
        <div className="mt-4 grid gap-4 xl:grid-cols-[minmax(0,1fr)_280px]">
          <div className="rounded-[18px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] p-4">
            <p className="text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
              Fixed range
            </p>
            <div className="mt-4 flex flex-wrap gap-2">
              {Array.from(
                { length: question.type === "scale_1_5" ? 5 : 10 },
                (_, scaleIndex) => scaleIndex + 1,
              ).map((value) => (
                <span
                  key={`${question.id}-scale-setup-${value}`}
                  className="flex h-9 w-9 items-center justify-center rounded-full border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] text-xs font-medium text-[hsl(var(--text-secondary))]"
                >
                  {value}
                </span>
              ))}
            </div>
            <div className="mt-4 flex items-center justify-between text-xs text-[hsl(var(--text-tertiary))]">
              <span>Low end</span>
              <span>High end</span>
            </div>
          </div>

          <div className="rounded-[18px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] p-4">
            <p className="text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
              Best used for
            </p>
            <p className="mt-3 text-sm leading-6 text-[hsl(var(--text-secondary))]">
              Pain level, severity, intensity, frequency, or any quick rating where the user should answer with one number.
            </p>
          </div>
        </div>
      )}

      {(question.type === "duration" || question.type === "numeric") && (
        <div className="mt-4 grid gap-4 xl:grid-cols-[minmax(0,1fr)_300px]">
          <div>
            <label className="block text-sm font-medium text-[hsl(var(--text-primary))]">Units</label>
            <Input
              value={question.units || ""}
              onChange={(event) => onUpdateQuestion(index, { units: event.target.value || undefined })}
              className="mt-2"
              placeholder={question.type === "duration" ? "days, weeks, months" : "mg, tablets, times per day"}
            />
            <div className="mt-3 flex flex-wrap gap-2">
              {unitPresets.map((preset) => (
                <Button
                  key={`${question.id}-${preset}`}
                  type="button"
                  variant={question.units === preset ? "secondary" : "outline"}
                  size="sm"
                  className="rounded-full"
                  onClick={() => onUpdateQuestion(index, { units: preset })}
                >
                  {preset}
                </Button>
              ))}
            </div>
          </div>

          <div className="rounded-[18px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] p-4">
            <p className="text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
              Example answer
            </p>
            <p className="mt-3 text-sm font-semibold text-[hsl(var(--text-primary))]">
              {question.type === "duration"
                ? `3 ${question.units || "days"}`
                : `2 ${question.units || "tablets"}`}
            </p>
            <p className="mt-3 text-sm leading-6 text-[hsl(var(--text-secondary))]">
              {question.type === "duration"
                ? "Use duration when the answer should explain how long the issue has been present."
                : "Use numeric when the answer is a measurable amount, count, or frequency."}
            </p>
          </div>
        </div>
      )}

      {question.type === "free_text" && (
        <div className="mt-4 grid gap-4 lg:grid-cols-2">
          <div className="rounded-[18px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] p-4">
            <p className="text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
              Best for
            </p>
            <p className="mt-3 text-sm leading-6 text-[hsl(var(--text-secondary))]">
              Symptoms, descriptions, or context that users need to explain in their own words.
            </p>
          </div>
          <div className="rounded-[18px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] p-4">
            <p className="text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
              Keep it clear
            </p>
            <p className="mt-3 text-sm leading-6 text-[hsl(var(--text-secondary))]">
              Ask one focused thing at a time so the written answer stays short and useful.
            </p>
          </div>
        </div>
      )}
    </div>
  );
};

type AnswerLogicRuleEditorProps = {
  question: EmbeddedQuestion;
  rule: QuestionAnswerLogicRule;
  ruleIndex: number;
  jumpOptions: EmbeddedQuestion[];
  products: Product[];
  canMoveUp: boolean;
  canMoveDown: boolean;
  onMoveRule: (direction: -1 | 1) => void;
  onRemoveRule: () => void;
  onUpdateRule: (patch: Partial<QuestionAnswerLogicRule>) => void;
  onUpdateDecision: (patch: Partial<QuestionFlowDecision>) => void;
  onAddProduct: () => void;
  onUpdateProduct: (productIndex: number, patch: Partial<QuestionProductDecision>) => void;
  onRemoveProduct: (productIndex: number) => void;
};

const AnswerLogicRuleEditor = ({
  question,
  rule,
  ruleIndex,
  jumpOptions,
  products,
  canMoveUp,
  canMoveDown,
  onMoveRule,
  onRemoveRule,
  onUpdateRule,
  onUpdateDecision,
  onAddProduct,
  onUpdateProduct,
  onRemoveProduct,
}: AnswerLogicRuleEditorProps) => {
  const operatorOptions = getLogicOperatorsForType(question.type);
  const decision = rule.decision ?? {};
  const decisionProducts = decision.products ?? [];
  const usesRange = rule.operator === "between";
  const isChoiceQuestion = CHOICE_TYPES.has(question.type);
  const isNumericQuestion = NUMERIC_LOGIC_TYPES.has(question.type);

  return (
    <div className="rounded-[22px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] p-5">
      <div className="flex flex-col gap-3 xl:flex-row xl:items-start xl:justify-between">
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="outline">{`Rule ${ruleIndex + 1}`}</Badge>
            <Badge variant="secondary">{operatorOptions.find((option) => option.value === rule.operator)?.label || rule.operator}</Badge>
          </div>
          <p className="text-sm text-[hsl(var(--text-secondary))]">
            This rule runs when the answer matches the condition below.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            type="button"
            variant="outline"
            size="icon"
            onClick={() => onMoveRule(-1)}
            disabled={!canMoveUp}
            aria-label={`Move rule ${ruleIndex + 1} up`}
          >
            <ArrowUp className="h-4 w-4" />
          </Button>
          <Button
            type="button"
            variant="outline"
            size="icon"
            onClick={() => onMoveRule(1)}
            disabled={!canMoveDown}
            aria-label={`Move rule ${ruleIndex + 1} down`}
          >
            <ArrowDown className="h-4 w-4" />
          </Button>
          <Button type="button" variant="outline" size="sm" onClick={onAddProduct}>
            <Plus className="h-4 w-4" />
            Add Product
          </Button>
          <Button type="button" variant="outline" size="sm" onClick={onRemoveRule}>
            <Trash2 className="h-4 w-4" />
            Remove Rule
          </Button>
        </div>
      </div>

      <div className="mt-4 rounded-[18px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] p-4">
        <p className="text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
          Match condition
        </p>

        <div className="mt-3 grid gap-4 lg:grid-cols-[220px_minmax(0,1fr)_minmax(0,1fr)]">
          <div>
            <label className="block text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
              Operator
            </label>
            <Select
              value={rule.operator}
              onValueChange={(value: QuestionAnswerLogicOperator) =>
                onUpdateRule({
                  operator: value,
                  value_to: value === "between" ? rule.value_to : undefined,
                })
              }
            >
              <SelectTrigger className="mt-2 h-10 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {operatorOptions.map((option) => (
                  <SelectItem key={`${question.id}-${rule.id}-${option.value}`} value={option.value}>
                    {option.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div>
            <label className="block text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
              {isChoiceQuestion ? "Answer option" : isNumericQuestion ? "Value" : "Text to match"}
            </label>
            {isChoiceQuestion ? (
              <Select
                value={rule.value ?? "__none"}
                onValueChange={(value) => onUpdateRule({ value: value === "__none" ? undefined : value })}
              >
                <SelectTrigger className="mt-2 h-10 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                  <SelectValue placeholder="Choose an option" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="__none">Choose an option</SelectItem>
                  {(question.options ?? []).map((option, optionIndex) => (
                    <SelectItem key={`${question.id}-${rule.id}-option-${optionIndex}`} value={option}>
                      {option}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            ) : (
              <Input
                value={rule.value ?? ""}
                onChange={(event) => onUpdateRule({ value: event.target.value || undefined })}
                className="mt-2 h-10"
                type={isNumericQuestion ? "number" : "text"}
                placeholder={isNumericQuestion ? "Enter a number" : "Enter text"}
              />
            )}
          </div>

          <div>
            <label className="block text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
              {usesRange ? "And value" : "Rule notes"}
            </label>
            {usesRange ? (
              <Input
                value={rule.value_to ?? ""}
                onChange={(event) => onUpdateRule({ value_to: event.target.value || undefined })}
                className="mt-2 h-10"
                type="number"
                placeholder="Upper value"
              />
            ) : (
              <div className="mt-2 rounded-[12px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] px-3 py-2 text-sm text-[hsl(var(--text-tertiary))]">
                {question.type === "multi_choice"
                  ? "If the user selects this option, this rule can add products and change the next step."
                  : question.type === "free_text"
                    ? "Use a clear keyword or phrase that should appear in the written answer."
                    : "If this rule matches, the actions below will run."}
              </div>
            )}
          </div>
        </div>

        {isChoiceQuestion && (question.options?.length ?? 0) === 0 && (
          <p className="mt-3 text-xs text-[hsl(var(--text-tertiary))]">
            Add answer options above before configuring logic rules for this question type.
          </p>
        )}
      </div>

      <div className="mt-4 grid gap-4 xl:grid-cols-[minmax(0,1.2fr)_minmax(280px,0.8fr)]">
        <div className="rounded-[18px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] p-4">
          <p className="text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
            After This Match
          </p>
          <div className="mt-3 space-y-3">
            <div className="flex items-center justify-between gap-4 rounded-[14px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] px-4 py-3">
              <span className="text-sm font-medium text-[hsl(var(--text-primary))]">Continue to next step</span>
              <Switch
                checked={decision.ask_next !== false}
                onCheckedChange={(checked) =>
                  onUpdateDecision({
                    ask_next: checked,
                    stop_questions: checked ? false : true,
                    next_question_id: checked ? decision.next_question_id : undefined,
                  })
                }
              />
            </div>
            <div className="flex items-center justify-between gap-4 rounded-[14px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] px-4 py-3">
              <span className="text-sm font-medium text-[hsl(var(--text-primary))]">Stop question flow</span>
              <Switch
                checked={Boolean(decision.stop_questions)}
                onCheckedChange={(checked) =>
                  onUpdateDecision({
                    stop_questions: checked,
                    ask_next: checked ? false : true,
                    next_question_id: checked ? undefined : decision.next_question_id,
                  })
                }
              />
            </div>
          </div>
        </div>

        <div className="rounded-[18px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] p-4">
          <label className="block text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
            Next Step
          </label>
          <Select
            value={getNextStepSelectValue(decision)}
            onValueChange={(value) => {
              if (value === NEXT_STEP_STOP_VALUE) {
                onUpdateDecision({
                  next_question_id: undefined,
                  ask_next: false,
                  stop_questions: true,
                });
                return;
              }

              if (value === NEXT_STEP_CONTINUE_VALUE) {
                onUpdateDecision({
                  next_question_id: undefined,
                  ask_next: true,
                  stop_questions: false,
                });
                return;
              }

              onUpdateDecision({
                next_question_id: value,
                ask_next: true,
                stop_questions: false,
              });
            }}
          >
            <SelectTrigger className="mt-2 h-10 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
              <SelectValue placeholder="Continue in order" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value={NEXT_STEP_CONTINUE_VALUE}>Continue in order</SelectItem>
              <SelectItem value={NEXT_STEP_STOP_VALUE}>Stop remaining questions</SelectItem>
              {jumpOptions.map((jumpQuestion) => (
                <SelectItem key={`${question.id}-${rule.id}-${jumpQuestion.id}`} value={jumpQuestion.id}>
                  {`Question ${jumpQuestion.order ?? "?"}: ${getQuestionTitle(jumpQuestion, (jumpQuestion.order ?? 1) - 1)}`}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          {jumpOptions.length === 0 && (
            <p className="mt-3 text-xs text-[hsl(var(--text-tertiary))]">
              Stop remaining questions will continue the health issue flow from symptom-based questions.
            </p>
          )}
        </div>
      </div>

      {decisionProducts.length === 0 ? (
        <div className="mt-4 rounded-[16px] border border-dashed border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] px-4 py-4 text-sm text-[hsl(var(--text-tertiary))]">
          No products added for this rule yet.
        </div>
      ) : (
        <div className="mt-4 space-y-3">
          {decisionProducts.map((productDecision, productIndex) => (
            <div
              key={`${rule.id}-product-${productIndex}`}
              className="rounded-[16px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] p-4"
            >
              <div className="grid gap-3 xl:grid-cols-[minmax(0,1.1fr)_minmax(0,0.8fr)_minmax(0,0.9fr)_auto]">
                <div>
                  <label className="block text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
                    Product
                  </label>
                  <Select
                    value={productDecision.product_id || "__none"}
                    onValueChange={(value) =>
                      onUpdateProduct(productIndex, {
                        product_id: value === "__none" ? "" : value,
                      })
                    }
                  >
                    <SelectTrigger className="mt-2 h-10 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                      <SelectValue placeholder="Select product" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="__none">Select product</SelectItem>
                      {products.map((product) => (
                        <SelectItem key={`${rule.id}-${product.id}`} value={product.id}>
                          {product.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div>
                  <label className="block text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
                    Dosage
                  </label>
                  <Input
                    value={productDecision.dosage || ""}
                    onChange={(event) =>
                      onUpdateProduct(productIndex, {
                        dosage: event.target.value || undefined,
                      })
                    }
                    className="mt-2 h-10"
                    placeholder="Optional"
                  />
                </div>

                <div>
                  <label className="block text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
                    Reason
                  </label>
                  <Input
                    value={productDecision.reason || ""}
                    onChange={(event) =>
                      onUpdateProduct(productIndex, {
                        reason: event.target.value || undefined,
                      })
                    }
                    className="mt-2 h-10"
                    placeholder="Optional"
                  />
                </div>

                <div className="flex items-end">
                  <Button type="button" variant="outline" size="sm" onClick={() => onRemoveProduct(productIndex)}>
                    <Trash2 className="h-4 w-4" />
                    Remove
                  </Button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

type BranchEditorProps = {
  branchKey: BranchKey;
  label: string;
  branch: QuestionFlowDecision;
  index: number;
  jumpOptions: EmbeddedQuestion[];
  products: Product[];
  onUpdateBranch: (index: number, branchKey: BranchKey, patch: Partial<QuestionFlowDecision>) => void;
  onAddBranchProduct: (index: number, branchKey: BranchKey) => void;
  onUpdateBranchProduct: (
    index: number,
    branchKey: BranchKey,
    productIndex: number,
    patch: Partial<QuestionProductDecision>,
  ) => void;
  onRemoveBranchProduct: (index: number, branchKey: BranchKey, productIndex: number) => void;
};

const BranchEditor = ({
  branchKey,
  label,
  branch,
  index,
  jumpOptions,
  products,
  onUpdateBranch,
  onAddBranchProduct,
  onUpdateBranchProduct,
  onRemoveBranchProduct,
}: BranchEditorProps) => {
  const branchProducts = branch.products ?? [];
  const badgeVariant = branchKey === "on_yes" ? "success" : "warning";

  return (
    <div className="rounded-[22px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] p-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-2">
          <Badge variant={badgeVariant}>{label}</Badge>
          <span className="text-xs uppercase tracking-[0.18em] text-[hsl(var(--text-tertiary))]">
            {branchProducts.length} product action{branchProducts.length === 1 ? "" : "s"}
          </span>
        </div>
        <Button type="button" variant="outline" size="sm" onClick={() => onAddBranchProduct(index, branchKey)}>
          <Plus className="h-4 w-4" />
          Add Product
        </Button>
      </div>

      <div className="mt-4 grid gap-4 xl:grid-cols-[minmax(0,1.2fr)_minmax(280px,0.8fr)]">
        <div className="rounded-[18px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] p-4">
          <p className="text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
            After This Answer
          </p>
          <div className="mt-3 space-y-3">
            <div className="flex items-center justify-between gap-4 rounded-[14px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] px-4 py-3">
              <span className="text-sm font-medium text-[hsl(var(--text-primary))]">Continue to next step</span>
              <Switch
                checked={branch.ask_next !== false}
                onCheckedChange={(checked) =>
                  onUpdateBranch(index, branchKey, {
                    ask_next: checked,
                    stop_questions: checked ? false : true,
                    next_question_id: checked ? branch.next_question_id : undefined,
                  })
                }
              />
            </div>
            <div className="flex items-center justify-between gap-4 rounded-[14px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] px-4 py-3">
              <span className="text-sm font-medium text-[hsl(var(--text-primary))]">Stop question flow</span>
              <Switch
                checked={Boolean(branch.stop_questions)}
                onCheckedChange={(checked) =>
                  onUpdateBranch(index, branchKey, {
                    stop_questions: checked,
                    ask_next: checked ? false : true,
                    next_question_id: checked ? undefined : branch.next_question_id,
                  })
                }
              />
            </div>
          </div>
        </div>

        <div className="rounded-[18px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] p-4">
          <label className="block text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
            Next Step
          </label>
          <Select
            value={getNextStepSelectValue(branch)}
            onValueChange={(value) => {
              if (value === NEXT_STEP_STOP_VALUE) {
                onUpdateBranch(index, branchKey, {
                  next_question_id: undefined,
                  ask_next: false,
                  stop_questions: true,
                });
                return;
              }

              if (value === NEXT_STEP_CONTINUE_VALUE) {
                onUpdateBranch(index, branchKey, {
                  next_question_id: undefined,
                  ask_next: true,
                  stop_questions: false,
                });
                return;
              }

              onUpdateBranch(index, branchKey, {
                next_question_id: value,
                ask_next: true,
                stop_questions: false,
              });
            }}
          >
            <SelectTrigger className="mt-2 h-10 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
              <SelectValue placeholder="Continue in order" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value={NEXT_STEP_CONTINUE_VALUE}>Continue in order</SelectItem>
              <SelectItem value={NEXT_STEP_STOP_VALUE}>Stop remaining questions</SelectItem>
              {jumpOptions.map((question) => (
                <SelectItem key={`${question.id}-jump-option`} value={question.id}>
                  {`Question ${question.order ?? "?"}: ${getQuestionTitle(question, (question.order ?? 1) - 1)}`}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          {jumpOptions.length === 0 && (
            <p className="mt-3 text-xs text-[hsl(var(--text-tertiary))]">
              Stop remaining questions will continue the health issue flow from symptom-based questions.
            </p>
          )}
        </div>
      </div>

      {branchProducts.length === 0 ? (
        <div className="mt-4 rounded-[16px] border border-dashed border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] px-4 py-4 text-sm text-[hsl(var(--text-tertiary))]">
          No products added for this answer.
        </div>
      ) : (
        <div className="mt-4 space-y-3">
          {branchProducts.map((decision, productIndex) => (
            <div
              key={`${branchKey}-product-${productIndex}`}
              className="rounded-[16px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] p-4"
            >
              <div className="grid gap-3 xl:grid-cols-[minmax(0,1.1fr)_minmax(0,0.8fr)_minmax(0,0.9fr)_auto]">
                <div>
                  <label className="block text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
                    Product
                  </label>
                  <Select
                    value={decision.product_id || "__none"}
                    onValueChange={(value) =>
                      onUpdateBranchProduct(index, branchKey, productIndex, {
                        product_id: value === "__none" ? "" : value,
                      })
                    }
                  >
                    <SelectTrigger className="mt-2 h-10 rounded-[12px] border border-[hsl(var(--stroke-100))] bg-[hsl(var(--surface-600))]">
                      <SelectValue placeholder="Select product" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="__none">Select product</SelectItem>
                      {products.map((product) => (
                        <SelectItem key={product.id} value={product.id}>
                          {product.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div>
                  <label className="block text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
                    Dosage
                  </label>
                  <Input
                    value={decision.dosage || ""}
                    onChange={(event) =>
                      onUpdateBranchProduct(index, branchKey, productIndex, {
                        dosage: event.target.value || undefined,
                      })
                    }
                    className="mt-2 h-10"
                    placeholder="Optional"
                  />
                </div>

                <div>
                  <label className="block text-xs font-medium uppercase tracking-[0.16em] text-[hsl(var(--text-tertiary))]">
                    Reason
                  </label>
                  <Input
                    value={decision.reason || ""}
                    onChange={(event) =>
                      onUpdateBranchProduct(index, branchKey, productIndex, {
                        reason: event.target.value || undefined,
                      })
                    }
                    className="mt-2 h-10"
                    placeholder="Optional"
                  />
                </div>

                <div className="flex items-end">
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => onRemoveBranchProduct(index, branchKey, productIndex)}
                  >
                    <Trash2 className="h-4 w-4" />
                    Remove
                  </Button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export const HealthIssueQuestionsWorkspace = ({
  healthIssueName,
  initialQuestions,
  products,
  onSave,
  onClose,
}: HealthIssueQuestionsWorkspaceProps) => {
  const [questions, setQuestions] = useState<EmbeddedQuestion[]>(normalizeQuestions(initialQuestions));
  const [pendingScrollQuestionId, setPendingScrollQuestionId] = useState<string | null>(null);
  const questionCardRefs = useRef<Record<string, HTMLDivElement | null>>({});

  useEffect(() => {
    setQuestions(normalizeQuestions(initialQuestions));
  }, [initialQuestions]);

  useEffect(() => {
    if (!pendingScrollQuestionId) return;

    const targetCard = questionCardRefs.current[pendingScrollQuestionId];
    if (!targetCard) return;

    window.requestAnimationFrame(() => {
      targetCard.scrollIntoView({ behavior: "smooth", block: "start" });
      const questionField = targetCard.querySelector("textarea");
      if (questionField instanceof HTMLTextAreaElement) {
        questionField.focus();
        const cursorPosition = questionField.value.length;
        questionField.setSelectionRange(cursorPosition, cursorPosition);
      }
    });

    setPendingScrollQuestionId(null);
  }, [pendingScrollQuestionId, questions]);

  const addQuestion = () => {
    const nextQuestion = createEmptyQuestion(questions.length);
    setQuestions((previous) => [...previous, nextQuestion]);
    setPendingScrollQuestionId(nextQuestion.id);
  };

  const updateQuestion = (index: number, patch: Partial<EmbeddedQuestion>) => {
    setQuestions((previous) =>
      previous.map((item, itemIndex) => (itemIndex === index ? { ...item, ...patch } : item)),
    );
  };

  const removeQuestion = (index: number) => {
    setQuestions((previous) => normalizeQuestions(previous.filter((_, itemIndex) => itemIndex !== index)));
  };

  const moveQuestion = (index: number, direction: -1 | 1) => {
    setQuestions((previous) => {
      const nextIndex = index + direction;
      if (nextIndex < 0 || nextIndex >= previous.length) return previous;

      const reordered = [...previous];
      const [question] = reordered.splice(index, 1);
      reordered.splice(nextIndex, 0, question);
      return normalizeQuestions(reordered);
    });
  };

  const updateBranch = (index: number, branchKey: BranchKey, patch: Partial<QuestionFlowDecision>) => {
    setQuestions((previous) =>
      previous.map((item, itemIndex) => {
        if (itemIndex !== index) return item;
        const current = item[branchKey] ?? {};
        return { ...item, [branchKey]: { ...current, ...patch } };
      }),
    );
  };

  const addBranchProduct = (index: number, branchKey: BranchKey) => {
    setQuestions((previous) =>
      previous.map((item, itemIndex) => {
        if (itemIndex !== index) return item;
        const current = item[branchKey] ?? {};
        const nextProducts = [
          ...(current.products ?? []),
          { product_id: "", dosage: "", reason: "" } satisfies QuestionProductDecision,
        ];
        return { ...item, [branchKey]: { ...current, products: nextProducts } };
      }),
    );
  };

  const updateBranchProduct = (
    index: number,
    branchKey: BranchKey,
    productIndex: number,
    patch: Partial<QuestionProductDecision>,
  ) => {
    setQuestions((previous) =>
      previous.map((item, itemIndex) => {
        if (itemIndex !== index) return item;
        const current = item[branchKey] ?? {};
        const nextProducts = (current.products ?? []).map((product, currentProductIndex) =>
          currentProductIndex === productIndex ? { ...product, ...patch } : product,
        );
        return { ...item, [branchKey]: { ...current, products: nextProducts } };
      }),
    );
  };

  const removeBranchProduct = (index: number, branchKey: BranchKey, productIndex: number) => {
    setQuestions((previous) =>
      previous.map((item, itemIndex) => {
        if (itemIndex !== index) return item;
        const current = item[branchKey] ?? {};
        const nextProducts = (current.products ?? []).filter((_, currentProductIndex) => currentProductIndex !== productIndex);
        return { ...item, [branchKey]: { ...current, products: nextProducts } };
      }),
    );
  };

  const addAnswerLogicRule = (index: number) => {
    setQuestions((previous) =>
      previous.map((item, itemIndex) => {
        if (itemIndex !== index || item.type === "yes_no") return item;
        return {
          ...item,
          answer_logic: [...(item.answer_logic ?? []), createEmptyAnswerLogicRule(item.type)],
        };
      }),
    );
  };

  const updateAnswerLogicRule = (
    index: number,
    ruleIndex: number,
    patch: Partial<QuestionAnswerLogicRule>,
  ) => {
    setQuestions((previous) =>
      previous.map((item, itemIndex) => {
        if (itemIndex !== index) return item;
        const nextRules = (item.answer_logic ?? []).map((rule, currentRuleIndex) =>
          currentRuleIndex === ruleIndex ? { ...rule, ...patch } : rule,
        );
        return { ...item, answer_logic: nextRules };
      }),
    );
  };

  const moveAnswerLogicRule = (index: number, ruleIndex: number, direction: -1 | 1) => {
    setQuestions((previous) =>
      previous.map((item, itemIndex) => {
        if (itemIndex !== index) return item;
        const nextIndex = ruleIndex + direction;
        const currentRules = item.answer_logic ?? [];
        if (nextIndex < 0 || nextIndex >= currentRules.length) return item;

        const reordered = [...currentRules];
        const [rule] = reordered.splice(ruleIndex, 1);
        reordered.splice(nextIndex, 0, rule);
        return { ...item, answer_logic: reordered };
      }),
    );
  };

  const removeAnswerLogicRule = (index: number, ruleIndex: number) => {
    setQuestions((previous) =>
      previous.map((item, itemIndex) => {
        if (itemIndex !== index) return item;
        return {
          ...item,
          answer_logic: (item.answer_logic ?? []).filter((_, currentRuleIndex) => currentRuleIndex !== ruleIndex),
        };
      }),
    );
  };

  const updateAnswerLogicDecision = (
    index: number,
    ruleIndex: number,
    patch: Partial<QuestionFlowDecision>,
  ) => {
    setQuestions((previous) =>
      previous.map((item, itemIndex) => {
        if (itemIndex !== index) return item;
        const nextRules = (item.answer_logic ?? []).map((rule, currentRuleIndex) => {
          if (currentRuleIndex !== ruleIndex) return rule;
          const currentDecision = rule.decision ?? {};
          return {
            ...rule,
            decision: { ...currentDecision, ...patch },
          };
        });
        return { ...item, answer_logic: nextRules };
      }),
    );
  };

  const addAnswerLogicProduct = (index: number, ruleIndex: number) => {
    setQuestions((previous) =>
      previous.map((item, itemIndex) => {
        if (itemIndex !== index) return item;
        const nextRules = (item.answer_logic ?? []).map((rule, currentRuleIndex) => {
          if (currentRuleIndex !== ruleIndex) return rule;
          return {
            ...rule,
            decision: {
              ...(rule.decision ?? {}),
              products: [
                ...((rule.decision?.products ?? []) as QuestionProductDecision[]),
                { product_id: "", dosage: "", reason: "" } satisfies QuestionProductDecision,
              ],
            },
          };
        });
        return { ...item, answer_logic: nextRules };
      }),
    );
  };

  const updateAnswerLogicProduct = (
    index: number,
    ruleIndex: number,
    productIndex: number,
    patch: Partial<QuestionProductDecision>,
  ) => {
    setQuestions((previous) =>
      previous.map((item, itemIndex) => {
        if (itemIndex !== index) return item;
        const nextRules = (item.answer_logic ?? []).map((rule, currentRuleIndex) => {
          if (currentRuleIndex !== ruleIndex) return rule;
          return {
            ...rule,
            decision: {
              ...(rule.decision ?? {}),
              products: (rule.decision?.products ?? []).map((product, currentProductIndex) =>
                currentProductIndex === productIndex ? { ...product, ...patch } : product,
              ),
            },
          };
        });
        return { ...item, answer_logic: nextRules };
      }),
    );
  };

  const removeAnswerLogicProduct = (index: number, ruleIndex: number, productIndex: number) => {
    setQuestions((previous) =>
      previous.map((item, itemIndex) => {
        if (itemIndex !== index) return item;
        const nextRules = (item.answer_logic ?? []).map((rule, currentRuleIndex) => {
          if (currentRuleIndex !== ruleIndex) return rule;
          return {
            ...rule,
            decision: {
              ...(rule.decision ?? {}),
              products: (rule.decision?.products ?? []).filter(
                (_, currentProductIndex) => currentProductIndex !== productIndex,
              ),
            },
          };
        });
        return { ...item, answer_logic: nextRules };
      }),
    );
  };

  const questionStats = useMemo(() => {
    const totalQuestions = questions.length;
    const branchingQuestions = questions.filter(
      (question) => question.type === "yes_no" || (question.answer_logic?.length ?? 0) > 0,
    ).length;
    const productActions = countBranchProducts(questions);
    return { totalQuestions, branchingQuestions, productActions };
  }, [questions]);

  const handleSave = () => {
    onSave(normalizeQuestions(questions));
  };

  return (
    <div className="space-y-5">
      <div className="overflow-hidden rounded-[28px] border border-[hsl(var(--stroke-200))] bg-[linear-gradient(135deg,_hsl(var(--surface-800)),_hsl(var(--surface-900)))] shadow-[var(--shadow-brand)]">
        <div className="px-6 py-6">
          <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
            <div className="max-w-3xl">
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant="warning">Question Designer</Badge>
                <span className="rounded-full border border-[hsl(var(--stroke-200))] px-3 py-1 text-xs uppercase tracking-[0.18em] text-[hsl(var(--text-secondary))]">
                  {healthIssueName || "Untitled health issue"}
                </span>
              </div>
              <h3 className="mt-4 text-[30px] font-semibold leading-tight text-[hsl(var(--text-primary))]">
                Design a cleaner question flow
              </h3>
              <p className="mt-2 max-w-2xl text-sm leading-6 text-[hsl(var(--text-secondary))]">
                Build the intake questions here, then save and return to the health issue form. Keep the flow short, direct, and easy for users to answer.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <Button variant="outline" onClick={onClose}>
                Back
              </Button>
              <Button onClick={handleSave}>Save Questions</Button>
            </div>
          </div>

          <div className="mt-5 grid gap-4 xl:grid-cols-[minmax(0,1fr)_360px]">
            <div className="rounded-[20px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-900) / 0.55)] p-4">
              <p className="text-xs font-medium uppercase tracking-[0.18em] text-[hsl(var(--text-tertiary))]">
                Instructions
              </p>
              <div className="mt-3 grid gap-3 md:grid-cols-2 xl:grid-cols-4">
                <div className="rounded-[14px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] px-4 py-3 text-sm text-[hsl(var(--text-secondary))]">
                  Keep each question short and focused on one thing.
                </div>
                <div className="rounded-[14px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] px-4 py-3 text-sm text-[hsl(var(--text-secondary))]">
                  Match the answer type to the kind of response you expect from the user.
                </div>
                <div className="rounded-[14px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] px-4 py-3 text-sm text-[hsl(var(--text-secondary))]">
                  Choice questions need options, and duration or numeric questions should have units.
                </div>
                <div className="rounded-[14px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] px-4 py-3 text-sm text-[hsl(var(--text-secondary))]">
                  Use Yes / No when the next step should change by answer.
                </div>
              </div>
              <div className="mt-4 flex flex-wrap gap-2">
                {QUESTION_TYPES.map((type) => (
                  <Badge key={`instruction-type-${type.value}`} variant="outline">
                    {type.label}
                  </Badge>
                ))}
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-3 xl:grid-cols-1">
              <div className="rounded-[18px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-900) / 0.55)] px-4 py-3">
                <div className="flex items-center gap-3">
                  <ClipboardList className="h-5 w-5 text-[hsl(var(--brand-primary))]" />
                  <div>
                    <p className="text-xl font-semibold text-[hsl(var(--text-primary))]">{questionStats.totalQuestions}</p>
                    <p className="text-xs uppercase tracking-[0.18em] text-[hsl(var(--text-tertiary))]">Questions</p>
                  </div>
                </div>
              </div>
              <div className="rounded-[18px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-900) / 0.55)] px-4 py-3">
                <div className="flex items-center gap-3">
                  <GitBranch className="h-5 w-5 text-[hsl(var(--brand-primary))]" />
                  <div>
                    <p className="text-xl font-semibold text-[hsl(var(--text-primary))]">{questionStats.branchingQuestions}</p>
                    <p className="text-xs uppercase tracking-[0.18em] text-[hsl(var(--text-tertiary))]">Answer Logic</p>
                  </div>
                </div>
              </div>
              <div className="rounded-[18px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-900) / 0.55)] px-4 py-3">
                <div className="flex items-center gap-3">
                  <ListChecks className="h-5 w-5 text-[hsl(var(--brand-primary))]" />
                  <div>
                    <p className="text-xl font-semibold text-[hsl(var(--text-primary))]">{questionStats.productActions}</p>
                    <p className="text-xs uppercase tracking-[0.18em] text-[hsl(var(--text-tertiary))]">Product Actions</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="space-y-4">
        <div className="flex flex-col gap-3 rounded-[22px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] p-4 shadow-[var(--shadow-base)] sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm font-semibold text-[hsl(var(--text-primary))]">Questions</p>
            <p className="mt-1 text-sm text-[hsl(var(--text-secondary))]">
              Add, reorder, and edit the flow below.
            </p>
          </div>
          <Button variant="outline" onClick={addQuestion}>
            <Plus className="h-4 w-4" />
            Add Question
          </Button>
        </div>

          {questions.length === 0 ? (
            <div className="rounded-[26px] border border-dashed border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] px-8 py-14 text-center shadow-[var(--shadow-base)]">
              <p className="text-lg font-semibold text-[hsl(var(--text-primary))]">No questions yet</p>
              <p className="mx-auto mt-2 max-w-lg text-sm leading-6 text-[hsl(var(--text-secondary))]">
                Add the first question to start building the intake flow for this health issue.
              </p>
              <Button className="mt-6" onClick={addQuestion}>
                <Plus className="h-4 w-4" />
                Add First Question
              </Button>
            </div>
          ) : (
            questions.map((question, index) => {
              const jumpOptions = questions.filter((candidate) => candidate.id !== question.id);
              const productActionCount = countQuestionProductActions(question);
              const jumpTargetCount = countQuestionJumpTargets(question);
              const typeMeta = getQuestionTypeMeta(question.type);

              return (
                <div
                  key={`${question.id}-${index}`}
                  ref={(element) => {
                    questionCardRefs.current[question.id] = element;
                  }}
                  className="overflow-hidden rounded-[26px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] shadow-[var(--shadow-base)]"
                >
                  <div className="border-b border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] px-5 py-4">
                    <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
                      <div className="space-y-3">
                        <div className="flex flex-wrap items-center gap-2">
                          <Badge variant="warning">{`Question ${index + 1}`}</Badge>
                          <Badge variant="outline">{getQuestionTypeLabel(question.type)}</Badge>
                          <Badge variant={question.required === false ? "secondary" : "success"}>
                            {question.required === false ? "Optional" : "Required"}
                          </Badge>
                        </div>
                        <h4 className="text-lg font-semibold text-[hsl(var(--text-primary))]">
                          {question.text.trim() || getQuestionTitle(question, index)}
                        </h4>
                      </div>

                      <div className="flex flex-wrap items-center gap-2">
                        <Button
                          type="button"
                          variant="outline"
                          size="icon"
                          onClick={() => moveQuestion(index, -1)}
                          disabled={index === 0}
                          aria-label={`Move question ${index + 1} up`}
                        >
                          <ArrowUp className="h-4 w-4" />
                        </Button>
                        <Button
                          type="button"
                          variant="outline"
                          size="icon"
                          onClick={() => moveQuestion(index, 1)}
                          disabled={index === questions.length - 1}
                          aria-label={`Move question ${index + 1} down`}
                        >
                          <ArrowDown className="h-4 w-4" />
                        </Button>
                        <Button type="button" variant="outline" onClick={() => removeQuestion(index)}>
                          <Trash2 className="h-4 w-4" />
                          Remove
                        </Button>
                      </div>
                    </div>
                  </div>

                  <div className="grid gap-6 px-5 py-5 2xl:grid-cols-[minmax(0,1fr)_320px]">
                    <div className="space-y-5">
                      <div className="grid gap-4">
                        <div>
                          <label className="block text-sm font-medium text-[hsl(var(--text-primary))]">
                            Question text
                          </label>
                          <Textarea
                            value={question.text}
                            onChange={(event) => updateQuestion(index, { text: event.target.value })}
                            className="mt-2 min-h-[110px] bg-[hsl(var(--surface-700))]"
                            placeholder="Example: How long have you been feeling this issue?"
                          />
                        </div>

                        <QuestionTypeSelector
                          question={question}
                          index={index}
                          onUpdateQuestion={updateQuestion}
                        />

                        <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_220px]">
                          <label className="block text-sm font-medium text-[hsl(var(--text-primary))]">
                            <span>Help text</span>
                            <Input
                              value={question.help_text || ""}
                              onChange={(event) =>
                                updateQuestion(index, { help_text: event.target.value || undefined })
                              }
                              className="mt-2"
                              placeholder="Optional helper text for the user"
                            />
                          </label>

                          <div className="rounded-[18px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] px-4 py-3">
                            <div className="flex items-center justify-between gap-3">
                              <label className="block text-sm font-medium text-[hsl(var(--text-primary))]">
                                Required
                              </label>
                              <Switch
                                checked={question.required !== false}
                                onCheckedChange={(checked) => updateQuestion(index, { required: checked })}
                              />
                            </div>
                          </div>
                        </div>

                        <QuestionTypeSetup
                          question={question}
                          index={index}
                          onUpdateQuestion={updateQuestion}
                        />
                      </div>

                      <div className="rounded-[22px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-900) / 0.35)] p-4">
                        <div className="flex items-center gap-2">
                          <GitBranch className="h-4 w-4 text-[hsl(var(--brand-primary))]" />
                          <p className="text-sm font-semibold text-[hsl(var(--text-primary))]">Answer Logic</p>
                        </div>
                        {question.type === "yes_no" ? (
                          <div className="mt-4 space-y-4">
                            <BranchEditor
                              branchKey="on_yes"
                              label="YES"
                              branch={question.on_yes ?? {}}
                              index={index}
                              jumpOptions={jumpOptions}
                              products={products}
                              onUpdateBranch={updateBranch}
                              onAddBranchProduct={addBranchProduct}
                              onUpdateBranchProduct={updateBranchProduct}
                              onRemoveBranchProduct={removeBranchProduct}
                            />
                            <BranchEditor
                              branchKey="on_no"
                              label="NO"
                              branch={question.on_no ?? {}}
                              index={index}
                              jumpOptions={jumpOptions}
                              products={products}
                              onUpdateBranch={updateBranch}
                              onAddBranchProduct={addBranchProduct}
                              onUpdateBranchProduct={updateBranchProduct}
                              onRemoveBranchProduct={removeBranchProduct}
                            />
                          </div>
                        ) : (
                          <div className="mt-4 space-y-4">
                            <div className="rounded-[18px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] p-4">
                              <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
                                <div>
                                  <p className="text-sm font-medium text-[hsl(var(--text-primary))]">
                                    Match rules for this answer type
                                  </p>
                                  <p className="mt-1 text-sm leading-6 text-[hsl(var(--text-secondary))]">
                                    Add rules like selecting an option, matching a keyword, or reaching a number threshold. Matching rules can add products, stop the flow, or jump ahead.
                                  </p>
                                </div>
                                <Button type="button" variant="outline" onClick={() => addAnswerLogicRule(index)}>
                                  <Plus className="h-4 w-4" />
                                  Add Rule
                                </Button>
                              </div>
                              <div className="mt-4 rounded-[14px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] px-4 py-3 text-xs leading-5 text-[hsl(var(--text-tertiary))]">
                                Rules are checked from top to bottom. Matching rules can add product actions, and the first matched rule with flow settings controls the next step.
                              </div>
                            </div>

                            {(question.answer_logic?.length ?? 0) === 0 ? (
                              <div className="rounded-[18px] border border-dashed border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] px-4 py-5 text-sm text-[hsl(var(--text-tertiary))]">
                                No rules yet. Add a rule if this question type should change the flow or product recommendations based on the answer.
                              </div>
                            ) : (
                              (question.answer_logic ?? []).map((rule, ruleIndex) => (
                                <AnswerLogicRuleEditor
                                  key={rule.id}
                                  question={question}
                                  rule={rule}
                                  ruleIndex={ruleIndex}
                                  jumpOptions={jumpOptions}
                                  products={products}
                                  canMoveUp={ruleIndex > 0}
                                  canMoveDown={ruleIndex < (question.answer_logic?.length ?? 0) - 1}
                                  onMoveRule={(direction) => moveAnswerLogicRule(index, ruleIndex, direction)}
                                  onRemoveRule={() => removeAnswerLogicRule(index, ruleIndex)}
                                  onUpdateRule={(patch) => updateAnswerLogicRule(index, ruleIndex, patch)}
                                  onUpdateDecision={(patch) => updateAnswerLogicDecision(index, ruleIndex, patch)}
                                  onAddProduct={() => addAnswerLogicProduct(index, ruleIndex)}
                                  onUpdateProduct={(productIndex, patch) =>
                                    updateAnswerLogicProduct(index, ruleIndex, productIndex, patch)
                                  }
                                  onRemoveProduct={(productIndex) =>
                                    removeAnswerLogicProduct(index, ruleIndex, productIndex)
                                  }
                                />
                              ))
                            )}
                          </div>
                        )}
                      </div>
                    </div>

                    <div className="space-y-4">
                      <div className="rounded-[22px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] p-4">
                        <div className="flex items-center justify-between gap-3">
                          <p className="text-xs font-medium uppercase tracking-[0.18em] text-[hsl(var(--text-tertiary))]">
                            Live preview
                          </p>
                          <Badge variant="outline">{typeMeta.label}</Badge>
                        </div>
                        <p className="mt-3 text-sm text-[hsl(var(--text-primary))]">
                          {question.text.trim() || "Your question text will show here."}
                        </p>
                        {question.help_text && (
                          <p className="mt-2 text-xs leading-5 text-[hsl(var(--text-tertiary))]">
                            {question.help_text}
                          </p>
                        )}
                        <div className="mt-4">
                          <QuestionAnswerPreview question={question} />
                        </div>
                      </div>

                      <div className="rounded-[22px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-700))] p-4">
                        <p className="text-xs font-medium uppercase tracking-[0.18em] text-[hsl(var(--text-tertiary))]">
                          At a glance
                        </p>
                        <div className="mt-4 space-y-3 text-sm text-[hsl(var(--text-secondary))]">
                          <div className="flex items-start justify-between gap-3">
                            <span>Type</span>
                            <span className="text-right font-medium text-[hsl(var(--text-primary))]">
                              {typeMeta.label}
                            </span>
                          </div>
                          <div className="flex items-start justify-between gap-3">
                            <span>Category</span>
                            <span className="text-right font-medium text-[hsl(var(--text-primary))]">
                              {typeMeta.category}
                            </span>
                          </div>
                          <div className="flex items-start justify-between gap-3">
                            <span>User answer</span>
                            <span className="max-w-[180px] text-right font-medium text-[hsl(var(--text-primary))]">
                              {getQuestionResponseSummary(question)}
                            </span>
                          </div>
                          <div className="flex items-start justify-between gap-3">
                            <span>Setup</span>
                            <span className="max-w-[180px] text-right font-medium text-[hsl(var(--text-primary))]">
                              {getQuestionSetupSummary(question)}
                            </span>
                          </div>
                          <div className="flex items-start justify-between gap-3">
                            <span>Logic rules</span>
                            <span className="font-medium text-[hsl(var(--text-primary))]">
                              {question.type === "yes_no" ? 2 : question.answer_logic?.length ?? 0}
                            </span>
                          </div>
                          <div className="flex items-start justify-between gap-3">
                            <span>Required</span>
                            <span className="font-medium text-[hsl(var(--text-primary))]">
                              {question.required === false ? "No" : "Yes"}
                            </span>
                          </div>
                          <div className="flex items-start justify-between gap-3">
                            <span>Product actions</span>
                            <span className="font-medium text-[hsl(var(--text-primary))]">
                              {productActionCount}
                            </span>
                          </div>
                          <div className="flex items-start justify-between gap-3">
                            <span>Jump targets</span>
                            <span className="font-medium text-[hsl(var(--text-primary))]">
                              {jumpTargetCount}
                            </span>
                          </div>
                          <div className="rounded-[16px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] px-3 py-3 text-xs leading-5 text-[hsl(var(--text-tertiary))]">
                            {typeMeta.answerHint}
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              );
            })
          )}

          <div className="flex flex-col gap-3 rounded-[22px] border border-[hsl(var(--stroke-200))] bg-[hsl(var(--surface-800))] p-5 shadow-[var(--shadow-base)] sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="text-sm font-semibold text-[hsl(var(--text-primary))]">Done editing?</p>
              <p className="mt-1 text-sm text-[hsl(var(--text-secondary))]">
                Save your questions here and continue with the rest of the health issue form.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <Button variant="outline" onClick={onClose}>
                Cancel
              </Button>
              <Button onClick={handleSave}>Save Questions</Button>
            </div>
          </div>
        </div>
    </div>
  );
};
