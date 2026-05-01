# Chunked Knowledge Architecture — The Invisible Healer

## Overview

The Invisible Healer uses a **chunked knowledge graph** to store health-related documentation. Instead of monolithic documents per health issue, information is broken into small, addressable chunks that the LLM can consume directly. The backend acts as a retrieval layer — the LLM never parses raw HTML/JSON blobs.

---

## Data Model

### Health Issue Knowledge Graph

```
Health Issue
├── content_html/text      (general HI content — edited via content editor)
│
├── Baseline Products (baseline_product_docs)
│   └── per product:
│       ├── doc_html/text              (whole-product doc: "how this product cures this HI")
│       └── ingredient_chunks[]        (per-ingredient docs)
│           └── per ingredient:
│               ├── ingredient, amount
│               └── doc_html/text      ("how this ingredient in this product cures this HI")
│
├── Baseline Remedies (baseline_remedy_docs)
│   └── per remedy:
│       └── doc_html/text              ("how/why/when this remedy works for this HI")
│
├── Related Symptoms (disease_symptoms link table)
│   └── per symptom:
│       ├── doc_hi_sym_html/text       ("how this symptom relates to this HI")
│       └── doc_ingredient_chunks[]    (per-product, per-ingredient docs)
│           └── per product:
│               └── per ingredient:
│                   └── doc_html/text  ("how this ingredient treating this symptom helps cure this HI")
│
└── Foods (health_issue_foods link table)
    └── per food: reason, notes
```

### Chunk Types

| Chunk | Stored In | Purpose |
|-------|-----------|---------|
| `baseline_product_docs[].doc_html` | health_issues entity | How product X cures HI |
| `baseline_product_docs[].ingredient_chunks[].doc_html` | health_issues entity | How ingredient Y in product X cures HI |
| `baseline_remedy_docs[].doc_html` | health_issues entity | How/why/when remedy Z works for HI |
| `doc_hi_sym_html` | disease_symptoms link | How symptom S relates to HI |
| `doc_ingredient_chunks[].ingredients[].doc_html` | disease_symptoms link | How ingredient Y treating symptom S helps cure HI |

### Dual-Source Pattern (Symptom-Product Docs)

When the LLM needs to explain "how Product X helps with Health Issue H through Symptom S", it gets two chunks:

1. **FETCHED from Symptom panel** — basic knowledge: "how ingredient Y treats symptom S" (stored on the Symptom/Product entity)
2. **WRITTEN in HI panel** — contextual knowledge: "how ingredient Y treating symptom S helps cure HI H" (stored in `doc_ingredient_chunks`)

This avoids duplication while adding HI-specific context.

---

## Pros

1. **Token efficiency**: Each chunk is ~100-500 tokens. The LLM never reads a 50K-token health issue blob. A single query retrieves 2-5 relevant chunks.

2. **Targeted retrieval**: Query "how does Zinc in Product X help with Migraine through Headache?" resolves to exactly the right chunks via graph traversal, not full-text search.

3. **Composability**: The same ingredient doc can be served in different contexts — answering questions about the product, the symptom, or the health issue — by combining different chunks.

4. **Incremental authoring**: Content authors can document one ingredient at a time. Incomplete documentation doesn't block the system — the LLM simply gets fewer chunks.

5. **No duplication**: Basic product-symptom knowledge lives in one place (Symptom panel). HI-specific context is additive, not a copy.

6. **LLM as reasoning layer**: The LLM rephrases, synthesizes, and asks intelligent follow-up questions rather than parsing documents. This is the correct architecture for conversational AI.

## Cons / Risks

1. **Combinatorial growth**: A health issue with 8 symptoms, 4 products each with 6 ingredients = ~192 ingredient chunks. Storage is fine, but **authoring burden** is real. Mitigation: most ingredient docs can be left empty — only document what matters.

2. **Staleness**: If a product's formulation changes (ingredient added/removed), ingredient chunks across every HI that references it become stale. There is currently no automated detection for this. Future improvement: track `formulation_version` and flag mismatches.

3. **No embedding/vector search yet**: Chunks are addressed by graph traversal (HI → Symptom → Product → Ingredient), not by semantic similarity. This is fine for structured queries but won't help for open-ended "tell me about headache remedies" queries. Future improvement: embed `doc_text` fields for hybrid retrieval.

4. **Authoring UX complexity**: The admin panel has nested dialogs (HI page → symptom doc dialog → product tab → ingredient editors). Deep nesting can be confusing. Mitigation: collapsible sections and clear labels.

5. **No versioning on chunks**: Edits overwrite previous content with no history. Future improvement: store `last_edited_at` per chunk, or integrate with a revision system.

---

## How to Start the Backend

### Prerequisites

- Python 3.12+
- A Supabase project (or local Supabase via Docker)
- Environment variables configured (`.env` file in `backend/`)

### Steps

1. **Install dependencies**:
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

2. **Run database migrations** (in order):
   ```bash
   # Apply all migrations to your Supabase database
   # If using Supabase CLI:
   supabase db push

   # Or manually apply SQL files in order:
   # 001_create_tables.sql through 013_add_baseline_docs.sql
   ```

   Key migrations for the chunked doc system:
   - `012_add_disease_symptom_docs.sql` — adds `doc_hi_sym_html`, `doc_hi_sym_text`, `doc_ingredient_chunks` to `disease_symptoms`
   - `013_add_baseline_docs.sql` — adds `baseline_product_docs`, `baseline_remedy_docs` to `health_issues`

3. **Start the backend server**:
   ```bash
   cd backend
   uvicorn app.main:app --reload --port 8000
   ```

4. **Verify**: Open `http://localhost:8000/docs` for the Swagger UI.

### Starting the Admin Frontend

```bash
cd admin-frontend
npm install
npm run dev
```

The admin frontend connects to the backend API (configured in the `.env` or API config file).

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────┐
│                  Admin Frontend                  │
│  (React + TipTap editors for each chunk)        │
└──────────────────────┬──────────────────────────┘
                       │ REST API
┌──────────────────────▼──────────────────────────┐
│                  Backend (FastAPI)                │
│  ┌─────────────┐  ┌─────────────┐               │
│  │ Entity Store │  │ Link Store  │               │
│  │ (JSON files) │  │ (JSON files)│               │
│  └──────┬──────┘  └──────┬──────┘               │
│         │                │                       │
│  health_issues/    disease_symptoms.json          │
│  ├── dis_migraine  health_issue_foods.json        │
│  │   ├── content_html                            │
│  │   ├── baseline_product_docs (JSONB)           │
│  │   └── baseline_remedy_docs (JSONB)            │
│  └── ...                                         │
└──────────────────────┬──────────────────────────┘
                       │ Supabase (backup/sync)
┌──────────────────────▼──────────────────────────┐
│              Supabase PostgreSQL                  │
│  health_issues table                             │
│  disease_symptoms table                          │
│  (JSONB columns for chunked docs)                │
└─────────────────────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────┐
│              Chat Bot (LLM Layer)                │
│  1. User asks question                           │
│  2. System identifies relevant HI + symptoms     │
│  3. Retrieves specific chunks via graph traversal│
│  4. LLM synthesizes answer from chunks           │
│  5. LLM can request more chunks if needed        │
└─────────────────────────────────────────────────┘
```

---

## File Reference

| File | What Changed |
|------|-------------|
| `backend/app/schemas/admin.py` | `IngredientDoc`, `ProductIngredientDocs`, `BaselineProductDoc`, `BaselineRemedyDoc` models; `baseline_product_docs`/`baseline_remedy_docs` on `HealthIssuePayload`; `doc_hi_sym_html/text` + `doc_ingredient_chunks` on `DiseaseSymptomLinkInput` |
| `backend/supabase/migrations/012_add_disease_symptom_docs.sql` | Adds doc columns to `disease_symptoms` table |
| `backend/supabase/migrations/013_add_baseline_docs.sql` | Adds `baseline_product_docs`/`baseline_remedy_docs` JSONB columns to `health_issues` table |
| `admin-frontend/src/features/admin/types.ts` | `IngredientDoc`, `ProductIngredientDocs`, `BaselineProductDoc`, `BaselineRemedyDoc` types; updated `HealthIssue` |
| `admin-frontend/src/features/admin/pages/HealthIssuesPage.tsx` | `MiniToolbar`, `IngredientEditor`, `SymptomDocDialog`, `BaselineProductDocDialog`, `BaselineRemedyDocDialog` components; "Add Doc" buttons on baseline products/remedies and symptom links |
| `admin-frontend/src/features/admin/pages/EntityContentEditorPage.tsx` | Passes through `baseline_product_docs`/`baseline_remedy_docs` fields |
| `backend/app/schemas/category.py` | Fixed `extra="ignore"` on Category model to prevent "Invalid category data" errors |
