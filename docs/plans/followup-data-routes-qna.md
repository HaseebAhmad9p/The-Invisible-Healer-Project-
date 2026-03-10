# Follow-up Data Routes Q&A Plan

Date: 2026-02-09
Status: In progress

## Goal
Define exactly what data must be loaded and returned for post-recommendation follow-up questions.

## Output Target
- A final minimal route set (no redundant routes).
- Required payload fields per route.
- Priority/fallback order where multiple data sources exist.
- Clear behavior for missing data.

## Working Q&A
Answers will be filled below as we go.

1. Which route families are mandatory in follow-up?
Answer: `confirmed_symptoms_list`, `symptom_overview` (or index-resolved symptom lookup), `HI<->Product + product formulation` (baseline), `HI<->Symptom_Rec_Products` (expanded usage), `Symptom<->Product (direct)`, `food_recommendations`, and `product_details` for dosage/directions.

2. Should we keep remedy routes in follow-up, or product-only?
Answer: Product-first is required. Remedy handling is not removed yet; keep as optional until final sign-off.

3. For product + symptom questions, should dosage always come from `HI->Symptom->Product` first, then `Symptom->Product`, then baseline?
Answer: Yes. Priority confirmed for follow-up planning.

4. Do you want ingredient-level explanations in follow-up answers, or only high-level product docs?
Answer: Adaptive depth based on conversation.
Answer: If user asks "how/why/detail" or repeats, return detailed ingredient chain.
Answer: For ingredient-disease questions, always explain symptom chain first, then diabetes chain.

5. Should food routes remain in follow-up or be removed?
Answer: Keep food route in follow-up (`food_recommendations` backed by HI<->Food linkage).

6. For symptom overview questions, do you want only symptom definition, or symptom-to-disease relationship as default?
Answer: basic overview and detailed one 

7. For baseline product/remedy list routes, keep them as separate routes or merge into one `recommendation_items` route?
Answer: Do not create a new merged route right now; expand existing `HI<->Symptom_Rec_Products` usage instead.

8. Should `unknown` route return clarification options, or fallback to generic message?
Answer: _pending_

9. What is the maximum response size for follow-up answers (short/medium/long)?
Answer: long

10. Should we expose internal source labels in answers (e.g., `HI-Symptom-Product`) or keep them hidden?
Answer: hidden

## Decisions (to finalize after Q&A)
- Planning mode only in this session (no implementation changes requested in this phase).
- For symptom-targeted follow-up recommendation questions, do not create a new route.
- Expand the usage surface of existing `HI<->Symptom_Rec_Products (HI->Symptom->Product, with dosage + ingredient docs)` when needed.
- Bot response style for this case should be direct, e.g.:
  - "Look at the recommendation box. For [symptom], use [product]."

## What Routes To Use Under Certain Scenarios
Use this section as the routing playbook for follow-up questions after recommendation is shown.

1. User asks: "What are my symptoms?"
Route: `confirmed_symptoms_list`
Notes: Returns symptoms confirmed during assessment.

2. User asks: "What is symptom #4?"
Route flow: `confirmed_symptoms_list` -> `symptom_overview`
Notes: First resolve index to symptom name, then return symptom basics.

3. User asks: "How is [symptom] related to my condition?"
Route: `HI<->Symptom`
Notes: Use direct HI-to-symptom relationship docs (from Health Issue admin linkage).

4. User asks: "What do you recommend I use?" right after referring to a symptom
Primary route: `HI<->Symptom_Rec_Products (HI->Symptom->Product)`
Notes: This is the preferred route family to answer symptom-targeted recommendation.
Notes: Expand this route usage if symptom is given by index or implied context.

5. User asks: "How does [product] help [symptom]?"
Route: `Symptom<->Product (direct)` (primary) + `HI<->Symptom_Rec_Products` (context/dosage)
Notes: Use direct symptom-product relationship docs first.
Notes: Use HI symptom-product route for symptom-in-condition context and dosage priority.

6. User asks: "How does [product] help my condition?"
Route: `HI<->Product + product formulation`
Notes: Uses baseline HI<->Product docs plus product formulation/ingredient context.

7. User asks: "What is dosage / direction of use for [product]?"
Route: `product_details`
Notes: Use for precise administration details (dosage, directions, duration, warnings).

8. User asks: "What ingredients are in [product]?"
Route: `product_ingredients_list`
Notes: Ingredient list with brief benefits.

9. User asks: "How does [ingredient] help?"
Route: `specific_ingredient_benefit`
Notes: Product ingredient benefit; can include symptom chain context.

10. User asks about remedies (if kept in scope)
Route: `remedy_disease_relationship`, `remedy_symptom_relationship`, or `remedy_details`
Notes: Keep optional unless remedy scope is finalized.

11. User asks: "Why do I have diabetes?" / "Why do I have [condition]?"
Route: `health_issue_overview`
Notes: Return disease-level explanation using:
Notes: Basic overview in form + detailed overview in document content.

12. User asks: "How does [product] help in diabetes?" after symptom-context discussion
Route flow: `Symptom<->Product (direct)` -> `HI<->Symptom_Rec_Products` -> `HI<->Product + product formulation`
Notes: First explain how product helps the referenced symptom.
Notes: Then continue how symptom-level help ultimately supports the health issue.
Notes: Use this chained explanation only when user asks both symptom + disease linkage.
Notes: For ingredient-level questions, keep same order but at ingredient granularity.

13. User asks: "Why is this food better for me?" / "How will this food help in diabetes?"
Route: `food_recommendations` (with HI<->Food relationship docs)
Notes: Explain food-to-condition benefits from health issue food linkage (include/avoid + reason).

14. User asks: "Tell me all products and how each helps in diabetes"
Route flow:
`HI<->Product + product formulation` + `HI<->Symptom_Rec_Products` + `Symptom<->Product (direct)`
Notes:
Return full recommendation set (baseline + symptom-targeted products) with one-line mechanism for each.
Notes:
Symptom products should be explained as symptom relief that ultimately supports diabetes management.

15. User asks: "What ingredients does this product have, and how do they help my disease?"
Route flow:
`Symptom<->Product (direct)` -> `HI<->Symptom_Rec_Products` -> `HI<->Product + product formulation`
Notes:
Present as chain in this exact order:
`symptom -> product -> ingredient` first, then
`health issue (diabetes) -> symptom -> product -> ingredient` continuation.
Notes:
Depth should be selected from conversation context (brief by default, detailed when user asks for mechanism/detail).

## Implementation Checklist (to fill after decisions)
- [x] Route list update
- [x] Fetcher consolidation
- [x] Formatter update
- [x] Tests/update checks (syntax + targeted smoke checks; full pytest unavailable in env)
- [x] Docs update

## Conversation Notes (2026-02-09)
1. User scenario: "I have all diabetes symptoms and ask follow-up questions."
2. User asked to identify route used for each answer.
3. For question pattern "what do you recommend I use?" after selecting a symptom:
   - Preferred logic: route through symptom-to-product mapping tied to health issue.
4. User explicitly requested:
   - Do not create a new route for this.
   - Expand existing `HI<->Symptom_Rec_Products` if wider handling is needed.
5. Confirmed Q&A:
   - User question: "Why do I have diabetes?"
   - Bot answer intent: Explain type 2 diabetes as insulin resistance plus reduced effective insulin response over time.
   - Route used: `health_issue_overview`
6. Route correction confirmed by user:
   - For symptom linkage question (e.g., cold feet/hands linked to disease), use `HI<->Symptom`.
   - Do not use `condition_overview` naming; use `health_issue_overview` with basic + detailed overview sources.
7. Confirmed Q&A:
   - User question: "What products do I use for cold feet and hands?"
   - Bot answer intent: Point user to recommendation box and list symptom-targeted products with dosage.
   - Routes used: `HI<->Symptom_Rec_Products`, `HI<->Symptom`
8. Confirmed Q&A:
   - User question: "How does Circulatory Support help cold feet/hands, and does it help in diabetes?"
   - Bot answer intent:
     - First answer symptom mechanism.
     - Then continue to health-issue mechanism (supportive role for diabetes context).
   - Routes used: `Symptom<->Product (direct)` -> `HI<->Symptom_Rec_Products` -> `HI<->Product + product formulation`
9. User rule confirmed:
   - If user asks only disease-level product question, disease route is enough.
   - If user asks symptom + disease together, always chain symptom route first, then disease route.
10. Route naming consolidation requested by user:
   - Use `HI<->Product + product formulation` for baseline disease-level product reasoning.
   - Use `HI<->Symptom_Rec_Products` for symptom-in-condition recommendation path.
   - Use `Symptom<->Product (direct)` for direct symptom-product mechanism.
   - Remove/avoid abstract labels `product_symptom_relationship` and `product_disease_relationship` if they only duplicate above.
11. Confirmed Q&A:
   - User question: "What food should I eat?"
   - Bot answer intent: List include foods and avoid foods for diabetes type 2.
   - Route used: `food_recommendations` (HI<->Food linkage context).
12. Confirmed Q&A:
   - User question: "Why is this food better for me? Why should I take this? How will it help cure diabetes?"
   - Bot answer intent:
     - Explain low-glycemic, fiber/protein, inflammation and insulin-sensitivity support.
     - Clarify support/management role for diabetes outcome.
   - Routes used: `food_recommendations`, `health_issue_overview`
13. Confirmed Q&A:
   - User question: "Tell me all products and how each helps in curing diabetes."
   - Bot answer intent:
     - Provide full mapped recommendation set (baseline + symptom products).
     - Explain one-line supportive role of each in diabetes management.
   - Routes used:
     - `HI<->Product + product formulation`
     - `HI<->Symptom_Rec_Products`
     - `Symptom<->Product (direct)`
14. Confirmed Q&A:
   - User question: "How many times should I take Circulatory Support? What is it for again?"
   - Bot answer intent:
     - Give exact mapped dosage.
     - Restate symptom-targeted purpose in condition context.
   - Routes used:
     - `HI<->Symptom_Rec_Products`
     - `Symptom<->Product (direct)`
     - `product_details`
15. Confirmed Q&A:
   - User question: "What ingredients does this product have, and how do they help solve my disease?"
   - Bot answer intent:
     - List formulation ingredients with disease-context mechanism.
     - Clarify supportive role (management context).
   - Routes used:
     - `HI<->Symptom_Rec_Products`
     - `HI<->Product + product formulation`
     - `Symptom<->Product (direct)`
16. User response-style rule confirmed:
   - Decide response depth from conversation context.
   - If user asks detail/mechanism, provide ingredient-level mechanism.
   - For disease questions tied to symptom product, always output symptom-first chain then diabetes continuation.
17. Intake question decision model confirmed:
   - Questions are independent decision nodes linked to HI<->Symptom, not symptom entities.
   - Per answer (`yes`/`no`) a question may:
     - add products with dosage,
     - add no products,
     - continue to next question,
     - stop/jump question flow.
   - Product overlap rule remains global:
     - choose higher dosage when same product appears across routes.
   - Output should retain context labels (e.g., `(for symptom X)`).
