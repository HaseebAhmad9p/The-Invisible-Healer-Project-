import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { FileDown, Pill, RotateCcw, Stethoscope, Utensils, Ban } from "lucide-react";
import type { PrescriptionPreview } from "@/features/chat/api/prescriptionApi";
import { Button } from "@/shared/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/shared/components/ui/dialog";

const PRESCRIPTION_TEMPLATE_PATH = "/print/tih-prescription-template.png";
const TEMPLATE_FONT_FAMILY = 'Calibri, "Segoe UI", Arial, sans-serif';

type PrescriptionFoodItem = {
  id: string;
  name: string;
  reason?: string | null;
  library_path?: string | null;
};

type PrescriptionPreviewWithFoods = PrescriptionPreview & {
  foods_to_include?: unknown;
  foods_to_avoid?: unknown;
};

const normalizeMarkdownToPlainText = (value: string): string =>
  value
    .replace(/\r\n/g, "\n")
    .replace(/\[([^\]]+)\]\(([^)]+)\)/g, "$1 ($2)")
    .replace(/^\s{0,3}#{1,6}\s+/gm, "")
    .replace(/\*\*(.*?)\*\*/g, "$1")
    .replace(/__(.*?)__/g, "$1")
    .replace(/`([^`]+)`/g, "$1")
    .replace(/^\s*[*-]\s+/gm, "- ")
    .trim();

const wrapLineToWidth = (ctx: CanvasRenderingContext2D, line: string, maxWidth: number): string[] => {
  const trimmed = line.trimEnd();
  if (!trimmed) {
    return [""];
  }

  const bulletMatch = trimmed.match(/^(\s*(?:-|\d+\.)\s+)(.*)$/);
  const prefix = bulletMatch ? bulletMatch[1] : "";
  const content = bulletMatch ? bulletMatch[2] : trimmed;
  const continuationPrefix = prefix ? " ".repeat(prefix.length) : "";

  const words = content.split(/\s+/).filter(Boolean);
  if (words.length === 0) {
    return [prefix.trimEnd()];
  }

  const wrapped: string[] = [];
  let current = "";

  for (const word of words) {
    const candidate = current ? `${current} ${word}` : word;
    const currentPrefix = wrapped.length === 0 ? prefix : continuationPrefix;
    if (ctx.measureText(`${currentPrefix}${candidate}`).width <= maxWidth) {
      current = candidate;
      continue;
    }

    if (current) {
      wrapped.push(`${currentPrefix}${current}`.trimEnd());
    }
    current = word;
  }

  if (current) {
    const currentPrefix = wrapped.length === 0 ? prefix : continuationPrefix;
    wrapped.push(`${currentPrefix}${current}`.trimEnd());
  }

  return wrapped.length > 0 ? wrapped : [trimmed];
};

// ✅ FIXED: supports backend `short_reason` + frontend `reason`
const coerceFoodItems = (value: unknown): PrescriptionFoodItem[] => {
  if (!Array.isArray(value)) {
    return [];
  }

  return value
    .map((item) => {
      if (!item || typeof item !== "object") {
        return null;
      }
      const raw = item as Record<string, unknown>;

      const id = typeof raw.id === "string" ? raw.id : "";
      const name = typeof raw.name === "string" ? raw.name : "";
      if (!id || !name) {
        return null;
      }

      const reason =
        typeof raw.reason === "string"
          ? raw.reason
          : typeof raw.short_reason === "string"
            ? raw.short_reason
            : null;

      const library_path = typeof raw.library_path === "string" ? raw.library_path : null;

      return { id, name, reason, library_path };
    })
    .filter(Boolean) as PrescriptionFoodItem[];
};

const buildPrintableText = (preview: PrescriptionPreview | null): string => {
  const now = new Date();
  const dateText = new Intl.DateTimeFormat("en-US", {
    year: "numeric",
    month: "long",
    day: "numeric",
  }).format(now);

  const condition = (preview?.condition_name || "Not set").trim();
  const severity = (preview?.severity || "").trim();
  const symptoms = (preview?.symptoms || []).filter(Boolean);
  const redFlags = (preview?.red_flags || []).filter(Boolean);
  const products = preview?.products || [];
  const remedies = preview?.remedies || [];

  // Foods (backward compatible while API typing catches up)
  const previewWithFoods = preview as PrescriptionPreviewWithFoods | null;
  const foodsToInclude = coerceFoodItems(previewWithFoods?.foods_to_include);
  const foodsToAvoid = coerceFoodItems(previewWithFoods?.foods_to_avoid);

  const recommendationText = normalizeMarkdownToPlainText(
    (preview?.prescription_text || preview?.recommendation_text || "").trim(),
  );

  const lines: string[] = [];
  lines.push("PRESCRIPTION");
  lines.push(`Date: ${dateText}`);
  lines.push(`Health Issue: ${condition}`);
  if (severity) {
    lines.push(`Severity: ${severity}`);
  }
  if (symptoms.length > 0) {
    lines.push(`Symptoms: ${symptoms.join(", ")}`);
  }
  lines.push("");

  if (products.length > 0 || remedies.length > 0 || foodsToInclude.length > 0 || foodsToAvoid.length > 0) {
    lines.push("Recommended Plan");
    lines.push("");

    let itemNo = 1;

    for (const product of products) {
      lines.push(`${itemNo}. ${product.name}`);
      if (product.dosage) {
        lines.push(`   Dosage: ${product.dosage}`);
      }
      if (product.directions) {
        lines.push(`   Direction of use: ${product.directions}`);
      }
      if (product.short_reason) {
        lines.push(`   Why: ${product.short_reason}`);
      }
      lines.push("");
      itemNo += 1;
    }

    for (const remedy of remedies) {
      lines.push(`${itemNo}. ${remedy.name}`);
      if (remedy.usage) {
        lines.push(`   Usage: ${remedy.usage}`);
      }
      if (remedy.short_reason) {
        lines.push(`   Why: ${remedy.short_reason}`);
      }
      lines.push("");
      itemNo += 1;
    }

    if (foodsToInclude.length > 0) {
      lines.push("Foods to Include");
      for (const food of foodsToInclude) {
        lines.push(`- ${food.name}${food.reason ? `: ${food.reason}` : ""}`);
      }
      lines.push("");
    }

    if (foodsToAvoid.length > 0) {
      lines.push("Foods to Avoid");
      for (const food of foodsToAvoid) {
        lines.push(`- ${food.name}${food.reason ? `: ${food.reason}` : ""}`);
      }
      lines.push("");
    }
  }

  if (recommendationText) {
    lines.push("Detailed Notes");
    lines.push("");
    lines.push(...recommendationText.split("\n"));
    lines.push("");
  }

  if (preview?.condition_video_url) {
    lines.push(
      `Condition video: ${preview.condition_video_title || "Condition overview video"} (${preview.condition_video_url})`,
    );
    lines.push("");
  }

  if (redFlags.length > 0) {
    lines.push("Important Safety Information");
    for (const flag of redFlags) {
      lines.push(`- ${flag}`);
    }
    lines.push("");
  }

  return lines.join("\n").trim();
};

const loadImage = (url: string): Promise<HTMLImageElement> =>
  new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = () => reject(new Error(`Failed to load image: ${url}`));
    image.src = url;
  });

const buildPrescriptionPageCanvases = async (preview: PrescriptionPreview | null): Promise<HTMLCanvasElement[]> => {
  const templateUrl = new URL(PRESCRIPTION_TEMPLATE_PATH, window.location.origin).toString();
  const template = await loadImage(templateUrl);
  const width = template.naturalWidth || 1414;
  const height = template.naturalHeight || 2000;

  const left = 120;
  const top = 240;
  const right = 120;
  const bottom = 250;
  const maxWidth = width - left - right;

  const fontSize = 28;
  const lineHeight = Math.round(fontSize * 1.42);

  const rawText = buildPrintableText(preview);
  const measureCanvas = document.createElement("canvas");
  measureCanvas.width = width;
  measureCanvas.height = height;
  const measureCtx = measureCanvas.getContext("2d");
  if (!measureCtx) {
    return [];
  }
  measureCtx.font = `${fontSize}px ${TEMPLATE_FONT_FAMILY}`;

  const logicalLines = rawText.split("\n");
  const wrappedLines = logicalLines.flatMap((line) => wrapLineToWidth(measureCtx, line, maxWidth));

  const maxLinesPerPage = Math.max(1, Math.floor((height - top - bottom) / lineHeight));
  const pages: string[][] = [];
  for (let i = 0; i < wrappedLines.length; i += maxLinesPerPage) {
    pages.push(wrappedLines.slice(i, i + maxLinesPerPage));
  }
  if (pages.length === 0) {
    pages.push([""]);
  }

  const totalPages = pages.length;
  const canvases: HTMLCanvasElement[] = [];

  for (let pageIndex = 0; pageIndex < totalPages; pageIndex += 1) {
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    if (!ctx) {
      return [];
    }

    ctx.drawImage(template, 0, 0, width, height);
    ctx.fillStyle = "#111827";
    ctx.font = `${fontSize}px ${TEMPLATE_FONT_FAMILY}`;
    ctx.textBaseline = "top";

    let y = top;
    for (const line of pages[pageIndex]) {
      ctx.fillText(line || " ", left, y);
      y += lineHeight;
    }

    const footer = `Page ${pageIndex + 1} of ${totalPages}`;
    ctx.font = `20px ${TEMPLATE_FONT_FAMILY}`;
    const footerWidth = ctx.measureText(footer).width;
    ctx.fillStyle = "#4b5563";
    ctx.fillText(footer, width - right - footerWidth, height - 110);
    canvases.push(canvas);
  }

  return canvases;
};

const downloadPrescriptionPdf = async (preview: PrescriptionPreview | null): Promise<number> => {
  try {
    const pages = await buildPrescriptionPageCanvases(preview);
    if (pages.length === 0) {
      return 0;
    }
    const { jsPDF } = await import("jspdf");

    const safeCondition = (preview?.condition_name || "prescription")
      .trim()
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "");

    const first = pages[0];
    const pdf = new jsPDF({
      orientation: "portrait",
      unit: "px",
      format: [first.width, first.height],
      hotfixes: ["px_scaling"],
      compress: true,
    });

    pages.forEach((canvas, index) => {
      if (index > 0) {
        pdf.addPage([canvas.width, canvas.height], "portrait");
      }
      pdf.addImage(canvas.toDataURL("image/png"), "PNG", 0, 0, canvas.width, canvas.height, undefined, "FAST");
    });

    const fileName = `TIH-prescription-${safeCondition || "sheet"}.pdf`;
    pdf.save(fileName);
    return pages.length;
  } catch (error) {
    console.error("Failed to download prescription PDF:", error);
    return 0;
  }
};

const downloadPrescriptionImage = async (preview: PrescriptionPreview | null): Promise<number> => {
  try {
    const pages = await buildPrescriptionPageCanvases(preview);
    if (pages.length === 0) {
      return 0;
    }

    const safeCondition = (preview?.condition_name || "prescription")
      .trim()
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-+|-+$/g, "");

    for (let pageIndex = 0; pageIndex < pages.length; pageIndex += 1) {
      const canvas = pages[pageIndex];
      const fileName = `TIH-prescription-${safeCondition || "sheet"}-page-${pageIndex + 1}.png`;
      const link = document.createElement("a");
      link.href = canvas.toDataURL("image/png");
      link.download = fileName;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      if (pageIndex < pages.length - 1) {
        await new Promise((resolve) => window.setTimeout(resolve, 120));
      }
    }

    return pages.length;
  } catch (error) {
    console.error("Failed to download prescription image:", error);
    return 0;
  }
};

type PrescriptionOverlayProps = {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  preview: PrescriptionPreview | null;
  onRestartAssessment?: () => void;
};

const PrescriptionOverlay = ({ open, onOpenChange, preview, onRestartAssessment }: PrescriptionOverlayProps) => {
  const [actionFeedback, setActionFeedback] = useState("");
  const products = preview?.products || [];
  const remedies = preview?.remedies || [];
  const previewWithFoods = preview as PrescriptionPreviewWithFoods | null;

  const foodsToInclude = useMemo(() => coerceFoodItems(previewWithFoods?.foods_to_include), [previewWithFoods]);
  const foodsToAvoid = useMemo(() => coerceFoodItems(previewWithFoods?.foods_to_avoid), [previewWithFoods]);

  // Determine flow and render appropriate fields
  const isSymptomFlow = preview?.flow === "symptom";
  const entityName = isSymptomFlow ? preview?.symptom_name : preview?.condition_name;
  const entityOverview = isSymptomFlow ? preview?.symptom_overview : preview?.condition_overview;
  const severity = !isSymptomFlow ? preview?.severity : undefined;
  const symptoms = !isSymptomFlow ? preview?.symptoms : undefined;
  const redFlags = !isSymptomFlow ? preview?.red_flags : undefined;
  const conditionVideoUrl = !isSymptomFlow ? preview?.condition_video_url : undefined;
  const conditionVideoTitle = !isSymptomFlow ? preview?.condition_video_title : undefined;

  const getProductContextLabels = (targetSymptoms: string[] = []) => {
    const labels: string[] = [];
    const seen = new Set<string>();

    if (!isSymptomFlow && entityName) {
      labels.push(`for ${entityName}`);
      seen.add(entityName.toLowerCase());
    }

    for (const symptom of targetSymptoms) {
      const normalized = symptom.trim();
      if (!normalized) {
        continue;
      }
      const key = normalized.toLowerCase();
      if (seen.has(key)) {
        continue;
      }
      labels.push(`for ${normalized}`);
      seen.add(key);
    }

    return labels;
  };

  const printPdf = async () => {
    const downloadedPages = await downloadPrescriptionPdf(preview);
    if (downloadedPages > 0) {
      setActionFeedback(
        downloadedPages === 1
          ? "Prescription PDF downloaded."
          : `Prescription PDF downloaded (${downloadedPages} pages).`,
      );
      return;
    }
    const fallbackPages = await downloadPrescriptionImage(preview);
    if (fallbackPages > 0) {
      setActionFeedback(
        fallbackPages === 1
          ? "PDF generation unavailable, downloaded PNG sheet."
          : `PDF generation unavailable, downloaded PNG sheets (${fallbackPages} pages).`,
      );
      return;
    }
    setActionFeedback("Could not generate PDF. Please try again.");
  };

  const restartAssessment = () => {
    onOpenChange(false);
    onRestartAssessment?.();
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="w-[96vw] max-w-5xl max-h-[90vh] overflow-hidden rounded-2xl border border-[hsl(var(--accent-200)/0.55)] bg-[linear-gradient(145deg,hsl(var(--surface-800)),hsl(var(--surface-700)))] p-0">
        <div className="max-h-[90vh] overflow-y-auto">
          <DialogHeader className="border-b border-[hsl(var(--border-subtle))] px-6 py-5">
            <div className="flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
              <div>
                <DialogTitle className="text-3xl leading-tight text-[hsl(var(--text-primary))]">
                  {preview?.review_required ? "Documented Options for Review" : "Prescription Recommendation"}
                </DialogTitle>
                <DialogDescription className="text-sm text-[hsl(var(--text-secondary))]">
                  Disease overview, recommendations, and food guidance
                </DialogDescription>
              </div>
              <div className="flex items-center gap-2">
                <Button type="button" variant="outline" size="sm" onClick={restartAssessment}>
                  <RotateCcw className="h-4 w-4" />
                  Restart
                </Button>
                <Button type="button" size="sm" onClick={() => void printPdf()} disabled={preview?.review_required}>
                  <FileDown className="h-4 w-4" />
                  Download PDF
                </Button>
              </div>
            </div>
            {actionFeedback && <p className="mt-1 text-xs text-[hsl(var(--text-tertiary))]">{actionFeedback}</p>}
          </DialogHeader>

          <div className="space-y-4 p-6">
            {preview?.notice && (
              <p role="note" className="rounded-xl border border-[hsl(var(--border-subtle))] p-4 text-sm text-[hsl(var(--text-primary))]">{preview.notice}</p>
            )}
            <section className="rounded-xl border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-700))] p-4">
              <div className="flex items-center gap-2">
                <Stethoscope className="h-5 w-5 text-[hsl(var(--accent-100))]" />
                <p className="text-lg font-semibold text-[hsl(var(--text-primary))]">
                  {isSymptomFlow ? "Symptom Information" : "Disease Basic Information"}
                </p>
              </div>
              <div className="mt-3 space-y-2 text-sm text-[hsl(var(--text-secondary))]">
                <p>
                  <span className="text-[hsl(var(--text-tertiary))]">
                    {isSymptomFlow ? "Symptom:" : "Health Issue:"}
                  </span>{" "}
                  <span className="text-[hsl(var(--text-primary))]">{entityName || "Not set"}</span>
                </p>
                {!isSymptomFlow && severity && (
                  <p>
                    <span className="text-[hsl(var(--text-tertiary))]">Severity:</span>{" "}
                    <span className="text-[hsl(var(--text-primary))]">{severity}</span>
                  </p>
                )}
                <p className="pt-1 text-[hsl(var(--text-primary))]">
                  {entityOverview || `No ${isSymptomFlow ? "symptom" : "disease"} overview available yet.`}
                </p>
                {conditionVideoUrl && (
                  <p className="pt-1">
                    <a
                      className="text-[hsl(var(--accent-100))] hover:underline"
                      href={conditionVideoUrl}
                      target="_blank"
                      rel="noreferrer"
                    >
                      {conditionVideoTitle || "Watch condition overview video"}
                    </a>
                  </p>
                )}
              </div>
            </section>

            <section className="rounded-xl border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-700))] p-4">
              <p className="text-lg font-semibold text-[hsl(var(--text-primary))]">Recommended Products</p>
              <div className="mt-3 space-y-3">
                {products.map((product) => {
                  const contextLabels = getProductContextLabels(product.target_symptoms || []);
                  return (
                    <article
                      key={product.id}
                      className="rounded-lg border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] p-3"
                    >
                      <div className="flex items-center gap-2">
                        <Pill className="h-4 w-4 text-[hsl(var(--accent-100))]" />
                        <p className="text-base font-semibold text-[hsl(var(--text-primary))]">
                          {product.name}
                          {contextLabels.map((label) => (
                            <span
                              key={`${product.id}-${label}`}
                              className="ml-2 text-xs font-medium text-[hsl(var(--text-secondary))]"
                            >
                              ({label})
                            </span>
                          ))}
                        </p>
                        {product.library_path && (
                          <Link
                            className="ml-auto text-xs text-[hsl(var(--accent-100))] hover:underline"
                            to={product.library_path}
                          >
                            View
                          </Link>
                        )}
                      </div>
                      <p className="mt-1 text-sm text-[hsl(var(--text-secondary))]">
                        <span className="text-[hsl(var(--text-tertiary))]">Dosage:</span> {product.dosage || "Not set"}
                      </p>
                      <p className="mt-1 text-sm text-[hsl(var(--text-secondary))]">
                        <span className="text-[hsl(var(--text-tertiary))]">Direction of use:</span>{" "}
                        {product.directions || "Not set"}
                      </p>
                      {product.short_reason && (
                        <p className="mt-1 text-sm text-[hsl(var(--text-secondary))]">
                          <span className="text-[hsl(var(--text-tertiary))]">Why:</span> {product.short_reason}
                        </p>
                      )}
                    </article>
                  );
                })}

                {products.length === 0 && (
                  <p className="text-sm text-[hsl(var(--text-tertiary))]">No recommendations found yet.</p>
                )}
              </div>
            </section>

            {remedies.length > 0 && (
              <section className="rounded-xl border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-700))] p-4">
                <p className="text-lg font-semibold text-[hsl(var(--text-primary))]">Home Remedies</p>
                <div className="mt-3 space-y-3">
                  {remedies.map((remedy) => (
                    <article
                      key={remedy.id}
                      className="rounded-lg border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] p-3"
                    >
                      <p className="text-base font-semibold text-[hsl(var(--text-primary))]">{remedy.name}</p>
                      <p className="mt-1 text-sm text-[hsl(var(--text-secondary))]">
                        <span className="text-[hsl(var(--text-tertiary))]">Usage:</span> {remedy.usage || "Not set"}
                      </p>
                      {remedy.short_reason && (
                        <p className="mt-1 text-sm text-[hsl(var(--text-secondary))]">
                          <span className="text-[hsl(var(--text-tertiary))]">Why:</span> {remedy.short_reason}
                        </p>
                      )}
                      {remedy.library_path && (
                        <div className="mt-2">
                          <Link className="text-xs text-[hsl(var(--accent-100))] hover:underline" to={remedy.library_path}>
                            View
                          </Link>
                        </div>
                      )}
                    </article>
                  ))}
                </div>
              </section>
            )}

            {(foodsToInclude.length > 0 || foodsToAvoid.length > 0) && (
              <section className="rounded-xl border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-700))] p-4">
                <p className="text-lg font-semibold text-[hsl(var(--text-primary))]">Food Guidance</p>

                {foodsToInclude.length > 0 && (
                  <div className="mt-3">
                    <div className="flex items-center gap-2">
                      <Utensils className="h-4 w-4 text-[hsl(var(--accent-100))]" />
                      <p className="text-sm font-semibold text-[hsl(var(--text-primary))]">Foods to Include</p>
                    </div>
                    <div className="mt-2 space-y-2">
                      {foodsToInclude.map((food) => (
                        <article
                          key={food.id}
                          className="rounded-lg border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] p-3"
                        >
                          <div className="flex items-start gap-2">
                            <p className="text-sm font-semibold text-[hsl(var(--text-primary))]">{food.name}</p>
                            {food.library_path && (
                              <Link
                                className="ml-auto text-xs text-[hsl(var(--accent-100))] hover:underline"
                                to={food.library_path}
                              >
                                View
                              </Link>
                            )}
                          </div>
                          <p className="mt-1 text-sm text-[hsl(var(--text-secondary))]">
                            <span className="text-[hsl(var(--text-tertiary))]">Why beneficial:</span>{" "}
                            {food.reason || "Not set"}
                          </p>
                        </article>
                      ))}
                    </div>
                  </div>
                )}

                {foodsToAvoid.length > 0 && (
                  <div className="mt-4">
                    <div className="flex items-center gap-2">
                      <Ban className="h-4 w-4 text-[hsl(var(--accent-100))]" />
                      <p className="text-sm font-semibold text-[hsl(var(--text-primary))]">Foods to Avoid</p>
                    </div>
                    <div className="mt-2 space-y-2">
                      {foodsToAvoid.map((food) => (
                        <article
                          key={food.id}
                          className="rounded-lg border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] p-3"
                        >
                          <div className="flex items-start gap-2">
                            <p className="text-sm font-semibold text-[hsl(var(--text-primary))]">{food.name}</p>
                            {food.library_path && (
                              <Link
                                className="ml-auto text-xs text-[hsl(var(--accent-100))] hover:underline"
                                to={food.library_path}
                              >
                                View
                              </Link>
                            )}
                          </div>
                          <p className="mt-1 text-sm text-[hsl(var(--text-secondary))]">
                            <span className="text-[hsl(var(--text-tertiary))]">Why avoid:</span> {food.reason || "Not set"}
                          </p>
                        </article>
                      ))}
                    </div>
                  </div>
                )}
              </section>
            )}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default PrescriptionOverlay;
