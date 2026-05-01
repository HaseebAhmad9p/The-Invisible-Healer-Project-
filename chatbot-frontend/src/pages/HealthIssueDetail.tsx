import { useCallback, useMemo } from "react";
import { Link, useParams } from "react-router-dom";
import DetailSection from "@/features/catalog/components/DetailSection";
import RichContent from "@/features/catalog/components/RichContent";
import { useCatalogDetail } from "@/features/catalog/hooks/useCatalogDetail";
import { healthIssueApi, type HealthIssueDetail } from "@/features/chat/api/healthIssueApi";
import CatalogShell from "@/layouts/CatalogShell";
import { Badge } from "@/shared/components/ui/badge";
import { Button } from "@/shared/components/ui/button";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/shared/components/ui/accordion";
import { Skeleton } from "@/shared/components/ui/skeleton";

const HealthIssueDetailPage = () => {
  const { id } = useParams();
  const fetchHealthIssue = useCallback((issueId: string) => healthIssueApi.get(issueId), []);
  const { data, status, error, reload } = useCatalogDetail<HealthIssueDetail>(id, fetchHealthIssue);

  const title = data?.name || "Health Issue";
  const subtitle = data?.category_name || data?.category_id || "Health issue details";
  const baselineRemedyDocIds = new Set((data?.baseline_remedy_docs || []).map((doc) => doc.remedy_id));
  const baselineRemediesWithoutDocs = (data?.baseline_remedies || []).filter(
    (remedy) => !baselineRemedyDocIds.has(remedy.id),
  );

  const baselineProductDocs = data?.baseline_product_docs || [];
  const baselineRemedyDocs = data?.baseline_remedy_docs || [];
  const baselineProductNameMap = new Map((data?.baseline_products || []).map((product) => [product.id, product.name]));
  const baselineProductIds = Array.from(
    new Set([
      ...baselineProductDocs.map((doc) => doc.product_id),
      ...(data?.baseline_products || []).map((product) => product.id),
    ]),
  );
  const baselineProductItems = baselineProductIds
    .filter((productId) => Boolean(productId))
    .map((productId) => {
      const doc = baselineProductDocs.find((item) => item.product_id === productId);
      return {
        id: productId,
        name: doc?.product_name || baselineProductNameMap.get(productId) || productId,
        doc,
      };
    });

  const normalizeIngredientName = (value?: string | null) =>
    (value || "")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, " ")
      .trim();

  const baselineIngredientDocMap = useMemo(() => {
    const map = new Map<string, { doc_html?: string | null; doc_text?: string | null }>();
    baselineProductItems.forEach((item) => {
      (item.doc?.ingredient_chunks || []).forEach((chunk) => {
        const normalized = normalizeIngredientName(chunk.ingredient);
        if (!item.id || !normalized) return;
        map.set(`${item.id}::${normalized}`, {
          doc_html: chunk.doc_html,
          doc_text: chunk.doc_text,
        });
      });
    });
    return map;
  }, [baselineProductItems]);

  const baselineRemedyDocMap = useMemo(() => {
    const map = new Map<string, { doc_html?: string | null; doc_text?: string | null }>();
    baselineRemedyDocs.forEach((doc) => {
      if (!doc.remedy_id) return;
      map.set(doc.remedy_id, { doc_html: doc.doc_html, doc_text: doc.doc_text });
    });
    return map;
  }, [baselineRemedyDocs]);

  const renderBadgeList = (items: string[], emptyLabel: string) => {
    if (items.length === 0) {
      return <p className="text-xs text-[hsl(var(--text-tertiary))]">{emptyLabel}</p>;
    }
    return (
      <div className="flex flex-wrap gap-2">
        {items.map((item) => (
          <Badge
            key={item}
            variant="secondary"
            className="border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] text-[hsl(var(--text-secondary))]"
          >
            {item}
          </Badge>
        ))}
      </div>
    );
  };

  const renderLinkedList = (
    items: { id: string; name?: string | null }[],
    emptyLabel: string,
    basePath?: string,
  ) => {
    if (items.length === 0) {
      return <p className="text-xs text-[hsl(var(--text-tertiary))]">{emptyLabel}</p>;
    }
    return (
      <ul className="space-y-2">
        {items.map((item) => (
          <li
            key={item.id}
            className="rounded-lg border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] px-3 py-2 text-xs text-[hsl(var(--text-primary))]"
          >
            {basePath ? (
              <Link className="font-medium hover:underline" to={`${basePath}/${item.id}`}>
                {item.name || item.id}
              </Link>
            ) : (
              <span>{item.name || item.id}</span>
            )}
          </li>
        ))}
      </ul>
    );
  };

  return (
    <CatalogShell
      title={title}
      subtitle={subtitle}
      actions={
        <Button asChild variant="outline" size="sm">
          <Link to="/health-issues">Back to list</Link>
        </Button>
      }
    >
      {status === "loading" && (
        <div className="space-y-4">
          <Skeleton className="h-6 w-48" />
          <Skeleton className="h-24 w-full rounded-2xl" />
          <div className="grid gap-4 lg:grid-cols-2">
            <Skeleton className="h-40 w-full rounded-2xl" />
            <Skeleton className="h-40 w-full rounded-2xl" />
            <Skeleton className="h-40 w-full rounded-2xl" />
            <Skeleton className="h-40 w-full rounded-2xl" />
          </div>
        </div>
      )}

      {status === "error" && (
        <div className="rounded-2xl border border-[hsl(var(--border-default))] bg-[hsl(var(--surface-700))] p-6 text-sm text-[hsl(var(--text-secondary))] space-y-3">
          <p>{error || "Unable to load health issue details."}</p>
          <Button variant="outline" size="sm" onClick={reload}>
            Retry
          </Button>
        </div>
      )}

      {status === "loaded" && data && (
        <div className="grid gap-6 lg:grid-cols-[240px_minmax(0,1fr)]">
          <div className="space-y-4 lg:sticky lg:top-6 lg:self-start">
            <div className="rounded-2xl border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] p-4">
              <p className="text-xs font-semibold uppercase tracking-wide text-[hsl(var(--text-tertiary))]">
                On this page
              </p>
              <ul className="mt-3 space-y-2 text-sm">
                <li>
                  <a className="text-[hsl(var(--text-primary))] hover:underline" href="#basic-overview">
                    Introduction
                  </a>
                </li>
                <li>
                  <a className="text-[hsl(var(--text-primary))] hover:underline" href="#why-do-i-have">
                    Why do I have {data?.name || "this"}?
                  </a>
                </li>
                <li>
                  <a className="text-[hsl(var(--text-primary))] hover:underline" href="#main-information">
                    How {data?.name || "it"} falls under {data?.category_name || "its category"}
                  </a>
                </li>
                <li>
                  <a className="text-[hsl(var(--text-primary))] hover:underline" href="#complete-overview">
                    Overview
                  </a>
                </li>
                <li>
                  <a className="text-[hsl(var(--text-primary))] hover:underline" href="#baseline-products">
                    Main products & ingredients
                  </a>
                </li>
                <li>
                  <a className="text-[hsl(var(--text-primary))] hover:underline" href="#baseline-remedies">
                    Remedies
                  </a>
                </li>
                <li>
                  <a className="text-[hsl(var(--text-primary))] hover:underline" href="#related-symptoms">
                    Related symptoms
                  </a>
                </li>
                <li>
                  <a className="text-[hsl(var(--text-primary))] hover:underline" href="#foods">
                    Foods & nutrition
                  </a>
                </li>
                <li>
                  <a className="text-[hsl(var(--text-primary))] hover:underline" href="#red-flags">
                    Red flags
                  </a>
                </li>
              </ul>
            </div>

            <DetailSection title="Quick facts">
              <div className="space-y-2 text-sm">
                <div className="flex items-center justify-between gap-4">
                  <span className="text-xs text-[hsl(var(--text-tertiary))]">Category</span>
                  {data.category_id ? (
                    <Link className="text-xs font-medium hover:underline" to={`/categories/${data.category_id}`}>
                      {data.category_name || data.category_id}
                    </Link>
                  ) : (
                    <span className="text-xs">Not set</span>
                  )}
                </div>
                <div className="flex items-center justify-between gap-4">
                  <span className="text-xs text-[hsl(var(--text-tertiary))]">Severity</span>
                  <span>{data.severity_class ? data.severity_class.replace(/_/g, " ") : "Not set"}</span>
                </div>
                <div className="flex items-center justify-between gap-4">
                  <span className="text-xs text-[hsl(var(--text-tertiary))]">Status</span>
                  <span>{data.status || "Unknown"}</span>
                </div>
                <div className="flex items-center justify-between gap-4">
                  <span className="text-xs text-[hsl(var(--text-tertiary))]">ID</span>
                  <span className="font-mono text-xs">{data.id}</span>
                </div>
              </div>
            </DetailSection>

            <DetailSection title="Aliases">
              {renderBadgeList(data.aliases || [], "No alternate names listed.")}
            </DetailSection>
          </div>

          <div className="space-y-6">
            <section id="basic-overview" className="scroll-mt-24">
              <DetailSection title="Introduction">
                <p className="text-sm text-[hsl(var(--text-secondary))]">
                  {data.overview || "No overview provided."}
                </p>
              </DetailSection>
            </section>

            <section id="why-do-i-have" className="scroll-mt-24">
              <DetailSection title={`Why do I have ${data.name}?`}>
                <RichContent html={data.why_do_i_have_html} text={data.why_do_i_have_text} />
                {!data.why_do_i_have_html && !data.why_do_i_have_text && (
                  <p className="text-xs text-[hsl(var(--text-tertiary))]">
                    No information added yet.
                  </p>
                )}
              </DetailSection>
            </section>

            <section id="main-information" className="scroll-mt-24">
              <DetailSection title={`How does ${data.name} fall under ${data.category_name || "its category"} category`}>
                <RichContent html={data.category_doc_html} text={data.category_doc_text} />
                {!data.category_doc_html && !data.category_doc_text && (
                  <p className="text-xs text-[hsl(var(--text-tertiary))]">
                    No information added yet.
                  </p>
                )}
              </DetailSection>
            </section>

            <section id="complete-overview" className="scroll-mt-24">
              <DetailSection title="Overview">
                <RichContent html={data.content_html} text={data.content_text} />
                {!data.content_html && !data.content_text && (
                  <p className="text-xs text-[hsl(var(--text-tertiary))]">
                    No detailed documentation available yet.
                  </p>
                )}
              </DetailSection>
            </section>

            <section id="baseline-products" className="scroll-mt-24">
              <DetailSection title="Main Products & Ingredients">
                {baselineProductItems.length > 0 ? (
                  <Accordion type="single" collapsible className="w-full">
                    {baselineProductItems.map((item) => (
                      <AccordionItem
                        key={item.id}
                        value={item.id}
                        id={`baseline-product-${item.id}`}
                        className="border border-[hsl(var(--border-subtle))] rounded-xl px-4 mb-3 bg-[hsl(var(--surface-800))]"
                      >
                        <AccordionTrigger className="text-sm font-semibold text-[hsl(var(--text-primary))]">
                          {item.name}
                        </AccordionTrigger>
                        <AccordionContent className="space-y-3">
                          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[hsl(var(--text-tertiary))]">
                            <Link className="font-medium text-[hsl(var(--text-primary))] hover:underline" to={`/products/${item.id}`}>
                              View product
                            </Link>
                            {item.doc?.dosage && <span>Dosage: {item.doc.dosage}</span>}
                          </div>

                          <RichContent html={item.doc?.doc_html} text={item.doc?.doc_text} />
                          {!item.doc?.doc_html && !item.doc?.doc_text && (
                            <p className="text-xs text-[hsl(var(--text-tertiary))]">
                              No product notes yet.
                            </p>
                          )}

                          <div className="space-y-2">
                            <p className="text-xs font-semibold uppercase tracking-wide text-[hsl(var(--text-tertiary))]">
                              Ingredients
                            </p>
                            {item.doc?.ingredient_chunks && item.doc.ingredient_chunks.length > 0 ? (
                              <ul className="space-y-2">
                                {item.doc.ingredient_chunks.map((chunk, index) => (
                                  <li
                                    key={`${item.id}-${index}`}
                                    className="rounded-lg border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-700))] p-3"
                                  >
                                    <div className="flex flex-wrap items-center justify-between gap-2">
                                      <span className="text-sm font-medium">{chunk.ingredient}</span>
                                      {chunk.amount && (
                                        <span className="text-xs text-[hsl(var(--text-tertiary))]">
                                          {chunk.amount}
                                        </span>
                                      )}
                                    </div>
                                    <RichContent html={chunk.doc_html} text={chunk.doc_text} className="mt-2 text-xs" />
                                    {!chunk.doc_html && !chunk.doc_text && (
                                      <p className="mt-2 text-xs text-[hsl(var(--text-tertiary))]">
                                        No ingredient notes yet.
                                      </p>
                                    )}
                                  </li>
                                ))}
                              </ul>
                            ) : (
                              <p className="text-xs text-[hsl(var(--text-tertiary))]">
                                No ingredient details added yet.
                              </p>
                            )}
                          </div>
                        </AccordionContent>
                      </AccordionItem>
                    ))}
                  </Accordion>
                ) : (
                  <p className="text-xs text-[hsl(var(--text-tertiary))]">No baseline products added yet.</p>
                )}
              </DetailSection>
            </section>

            <section id="baseline-remedies" className="scroll-mt-24">
              <DetailSection title="Remedies">
                {data.baseline_remedy_docs && data.baseline_remedy_docs.length > 0 ? (
                  <div className="space-y-3">
                    {data.baseline_remedy_docs.map((doc) => (
                      <div
                        key={doc.remedy_id}
                        id={`baseline-remedy-${doc.remedy_id}`}
                        className="rounded-xl border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] p-4 space-y-2"
                      >
                        <Link className="text-sm font-semibold hover:underline" to={`/remedies/${doc.remedy_id}`}>
                          {doc.remedy_name || doc.remedy_id}
                        </Link>
                        <RichContent html={doc.doc_html} text={doc.doc_text} />
                        {!doc.doc_html && !doc.doc_text && (
                          <p className="text-xs text-[hsl(var(--text-tertiary))]">No remedy notes yet.</p>
                        )}
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs text-[hsl(var(--text-tertiary))]">No baseline remedies documented yet.</p>
                )}

                {baselineRemediesWithoutDocs.length > 0 && (
                  <div className="mt-4 space-y-2">
                    <p className="text-xs font-semibold uppercase tracking-wide text-[hsl(var(--text-tertiary))]">
                      Other baseline remedies
                    </p>
                    {renderLinkedList(baselineRemediesWithoutDocs, "No baseline remedies listed.", "/remedies")}
                  </div>
                )}
              </DetailSection>
            </section>

            <section id="related-symptoms" className="scroll-mt-24">
              <DetailSection title="Related Symptoms & Treatments">
                {data.related_symptoms && data.related_symptoms.length > 0 ? (
                  <Accordion type="single" collapsible className="w-full">
                    {data.related_symptoms.map((symptom) => (
                      <AccordionItem
                        key={symptom.symptom_id}
                        value={`symptom-${symptom.symptom_id}`}
                        className="border border-[hsl(var(--border-subtle))] rounded-xl px-4 mb-3 bg-[hsl(var(--surface-800))]"
                      >
                        <AccordionTrigger className="text-sm font-semibold text-[hsl(var(--text-primary))]">
                          <div className="flex flex-1 items-center justify-between gap-3">
                            <span>{symptom.name || symptom.symptom_id}</span>
                            <div className="hidden sm:flex flex-wrap gap-2 text-[11px] text-[hsl(var(--text-tertiary))]">
                              <span>Weight: {Math.round((symptom.weight ?? 0) * 100)}%</span>
                              {symptom.typical && <span>Typical: {symptom.typical.replace(/_/g, " ")}</span>}
                              {symptom.is_hallmark && <span>Hallmark</span>}
                            </div>
                          </div>
                        </AccordionTrigger>
                        <AccordionContent className="space-y-3">
                          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[hsl(var(--text-tertiary))]">
                            <Link className="font-medium text-[hsl(var(--text-primary))] hover:underline" to={`/symptoms/${symptom.symptom_id}`}>
                              View symptom
                            </Link>
                            <div className="flex flex-wrap gap-2">
                              <span>Weight: {Math.round((symptom.weight ?? 0) * 100)}%</span>
                              {symptom.typical && <span>Typical: {symptom.typical.replace(/_/g, " ")}</span>}
                              {symptom.is_hallmark && <span>Hallmark</span>}
                            </div>
                          </div>

                          {symptom.overview && (
                            <p className="text-xs text-[hsl(var(--text-secondary))]">{symptom.overview}</p>
                          )}

                          <div>
                            <p className="text-xs font-semibold uppercase tracking-wide text-[hsl(var(--text-tertiary))]">
                              How it relates
                            </p>
                            <RichContent html={symptom.doc_hi_sym_html} text={symptom.doc_hi_sym_text} />
                            {!symptom.doc_hi_sym_html && !symptom.doc_hi_sym_text && (
                              <p className="text-xs text-[hsl(var(--text-tertiary))]">
                                No relationship notes yet.
                              </p>
                            )}
                          </div>

                          <div className="space-y-2">
                            <p className="text-xs font-semibold uppercase tracking-wide text-[hsl(var(--text-tertiary))]">
                              Products & ingredients for this symptom
                            </p>
                            {symptom.doc_ingredient_chunks && symptom.doc_ingredient_chunks.length > 0 ? (
                              <Accordion type="single" collapsible className="w-full">
                                {symptom.doc_ingredient_chunks.map((productDoc, index) => {
                                  const productId = productDoc.product_id || `${symptom.symptom_id}-${index}`;
                                  return (
                                    <AccordionItem
                                      key={`${symptom.symptom_id}-${index}`}
                                      value={`symptom-${symptom.symptom_id}-product-${productId}`}
                                      className="border border-[hsl(var(--border-subtle))] rounded-lg px-3 mb-2 bg-[hsl(var(--surface-700))]"
                                    >
                                      <AccordionTrigger className="text-sm font-medium text-[hsl(var(--text-primary))]">
                                        {productDoc.product_name || productDoc.product_id}
                                      </AccordionTrigger>
                                      <AccordionContent className="space-y-2">
                                        <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[hsl(var(--text-tertiary))]">
                                          {productDoc.product_id ? (
                                            <div className="flex flex-wrap items-center gap-2">
                                              <Link className="font-medium text-[hsl(var(--text-primary))] hover:underline" to={`/products/${productDoc.product_id}`}>
                                                View product
                                              </Link>
                                              <a
                                                className="text-[11px] text-[hsl(var(--text-tertiary))] hover:underline"
                                                href={`#baseline-product-${productDoc.product_id}`}
                                              >
                                                Jump to condition-level notes
                                              </a>
                                            </div>
                                          ) : (
                                            <span>Product</span>
                                          )}
                                          {productDoc.dosage && <span>Dosage: {productDoc.dosage}</span>}
                                        </div>
                                        {productDoc.ingredients && productDoc.ingredients.length > 0 ? (
                                          <ul className="space-y-2">
                                            {productDoc.ingredients.map((ingredient, ingIndex) => (
                                              (() => {
                                                const continuation = productDoc.product_id
                                                  ? baselineIngredientDocMap.get(
                                                      `${productDoc.product_id}::${normalizeIngredientName(ingredient.ingredient)}`,
                                                    )
                                                  : undefined;
                                                const continuationText = (continuation?.doc_text || "").trim();
                                                const currentText = (ingredient.doc_text || "").trim();
                                                const showContinuation =
                                                  !!continuation && !!(continuation.doc_html || continuation.doc_text) && continuationText !== currentText;
                                                return (
                                              <li
                                                key={`${symptom.symptom_id}-${index}-${ingIndex}`}
                                                className="rounded-md border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] p-2"
                                              >
                                                <div className="flex flex-wrap items-center justify-between gap-2">
                                                  <span className="text-sm font-medium">{ingredient.ingredient}</span>
                                                  {ingredient.amount && (
                                                    <span className="text-xs text-[hsl(var(--text-tertiary))]">
                                                      {ingredient.amount}
                                                    </span>
                                                  )}
                                                </div>
                                                <RichContent
                                                  html={ingredient.doc_html}
                                                  text={ingredient.doc_text}
                                                  className="mt-2 text-xs"
                                                />
                                                {!ingredient.doc_html && !ingredient.doc_text && (
                                                  <p className="mt-2 text-xs text-[hsl(var(--text-tertiary))]">
                                                    No ingredient notes yet.
                                                  </p>
                                                )}

                                                {showContinuation && (
                                                  <div className="mt-2 rounded-md border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-700))] p-2">
                                                    <p className="text-[11px] font-semibold uppercase tracking-wide text-[hsl(var(--text-tertiary))]">
                                                      Condition-level continuation
                                                    </p>
                                                    <RichContent
                                                      html={continuation.doc_html}
                                                      text={continuation.doc_text}
                                                      className="mt-1 text-xs"
                                                    />
                                                  </div>
                                                )}
                                              </li>
                                                );
                                              })()
                                            ))}
                                          </ul>
                                        ) : (
                                          <p className="text-xs text-[hsl(var(--text-tertiary))]">
                                            No ingredient notes for this product.
                                          </p>
                                        )}
                                      </AccordionContent>
                                    </AccordionItem>
                                  );
                                })}
                              </Accordion>
                            ) : (
                              <p className="text-xs text-[hsl(var(--text-tertiary))]">
                                No product documentation for this symptom yet.
                              </p>
                            )}
                          </div>

                          <div className="space-y-2">
                            <p className="text-xs font-semibold uppercase tracking-wide text-[hsl(var(--text-tertiary))]">
                              Remedies for this symptom
                            </p>
                            {symptom.doc_remedy_chunks && symptom.doc_remedy_chunks.length > 0 ? (
                              <ul className="space-y-2">
                                {symptom.doc_remedy_chunks.map((remedyDoc, remedyIndex) => {
                                  const continuation = remedyDoc.remedy_id
                                    ? baselineRemedyDocMap.get(remedyDoc.remedy_id)
                                    : undefined;
                                  const continuationText = (continuation?.doc_text || "").trim();
                                  const currentText = (remedyDoc.doc_text || "").trim();
                                  const showContinuation =
                                    !!continuation && !!(continuation.doc_html || continuation.doc_text) && continuationText !== currentText;
                                  return (
                                    <li
                                      key={`${symptom.symptom_id}-remedy-${remedyDoc.remedy_id || remedyIndex}`}
                                      className="rounded-md border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-700))] p-3"
                                    >
                                      <div className="flex flex-wrap items-center justify-between gap-2">
                                        <span className="text-sm font-medium">{remedyDoc.remedy_name || remedyDoc.remedy_id}</span>
                                        {remedyDoc.remedy_id && (
                                          <div className="flex flex-wrap items-center gap-2 text-xs">
                                            <Link className="font-medium text-[hsl(var(--text-primary))] hover:underline" to={`/remedies/${remedyDoc.remedy_id}`}>
                                              View remedy
                                            </Link>
                                            <a
                                              className="text-[11px] text-[hsl(var(--text-tertiary))] hover:underline"
                                              href={`#baseline-remedy-${remedyDoc.remedy_id}`}
                                            >
                                              Jump to condition-level notes
                                            </a>
                                          </div>
                                        )}
                                      </div>
                                      <RichContent html={remedyDoc.doc_html} text={remedyDoc.doc_text} className="mt-2 text-xs" />
                                      {!remedyDoc.doc_html && !remedyDoc.doc_text && (
                                        <p className="mt-2 text-xs text-[hsl(var(--text-tertiary))]">
                                          No remedy notes yet.
                                        </p>
                                      )}
                                      {showContinuation && (
                                        <div className="mt-2 rounded-md border border-[hsl(var(--border-subtle))] bg-[hsl(var(--surface-800))] p-2">
                                          <p className="text-[11px] font-semibold uppercase tracking-wide text-[hsl(var(--text-tertiary))]">
                                            Condition-level continuation
                                          </p>
                                          <RichContent
                                            html={continuation.doc_html}
                                            text={continuation.doc_text}
                                            className="mt-1 text-xs"
                                          />
                                        </div>
                                      )}
                                    </li>
                                  );
                                })}
                              </ul>
                            ) : (
                              <p className="text-xs text-[hsl(var(--text-tertiary))]">
                                No remedy documentation for this symptom yet.
                              </p>
                            )}
                          </div>
                        </AccordionContent>
                      </AccordionItem>
                    ))}
                  </Accordion>
                ) : (
                  <p className="text-xs text-[hsl(var(--text-tertiary))]">No related symptoms linked.</p>
                )}
              </DetailSection>
            </section>

            <section id="foods" className="scroll-mt-24">
              <DetailSection title="Foods & Nutrition">
                <div className="grid gap-4 md:grid-cols-2">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wide text-[hsl(var(--text-tertiary))]">
                      Foods to include
                    </p>
                    {renderLinkedList(data.foods_to_include || [], "No include foods listed.", "/foods")}
                  </div>
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wide text-[hsl(var(--text-tertiary))]">
                      Foods to avoid
                    </p>
                    {renderLinkedList(data.foods_to_avoid || [], "No avoid foods listed.", "/foods")}
                  </div>
                </div>
              </DetailSection>
            </section>

            <section id="red-flags" className="scroll-mt-24">
              <DetailSection title="Red Flags">
                {renderLinkedList(data.red_flags || [], "No red flags associated.")}
              </DetailSection>
            </section>
          </div>
        </div>
      )}
    </CatalogShell>
  );
};

export default HealthIssueDetailPage;
