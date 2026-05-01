# Database Schema - Case 1: User Knows Health Issue

## Tables Used in Case 1

For Case 1, we primarily use these tables:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        CASE 1 DATABASE TABLES                               │
└─────────────────────────────────────────────────────────────────────────────┘

┌──────────────────┐         ┌────────────────────┐         ┌──────────────────┐
│  health_issues   │         │  disease_symptoms  │         │    symptoms      │
├──────────────────┤         ├────────────────────┤         ├──────────────────┤
│ id ◄─────────────┼────────▶│ disease_id         │◀────────┼─► id             │
│ name             │         │ symptom_id ────────┼─────────┼──►               │
│ overview         │         │ weight             │         │ name             │
│ aliases[]        │         │ is_hallmark        │         │ overview         │
│ severity_class   │         │ typical            │         │ questions (JSONB)│
│ baseline_        │         └────────────────────┘         └──────────────────┘
│   product_ids[]  │
│ baseline_        │
│   remedy_ids[]   │         ┌──────────────────┐           ┌──────────────────┐
│ red_flag_ids[]   │         │    products      │           │    remedies      │
└──────────────────┘         ├──────────────────┤           ├──────────────────┤
                             │ id               │           │ id               │
                             │ name             │           │ name             │
                             │ formulation      │           │ action_type      │
                             │ warnings[]       │           │ instructions     │
                             │ recommended_     │           │ warnings[]       │
                             │   dosage         │           │ linked_symptoms  │
                             │ linked_symptoms  │           │   (JSONB)        │
                             │   (JSONB)        │           └──────────────────┘
                             └──────────────────┘

┌──────────────────┐         ┌──────────────────┐
│  chat_sessions   │         │  red_flags       │
├──────────────────┤         ├──────────────────┤
│ session_id       │         │ id               │
│ phase            │         │ name             │
│ health_issue_id  │         │ urgency          │
│ symptoms_to_     │         │ message          │
│   check[]        │         │ triggers (JSONB) │
│ current_symptom_ │         └──────────────────┘
│   index          │
│ answers (JSONB)  │
└──────────────────┘
```

## Table Details

### 1. health_issues

The main entity - the condition the user states they have.

```sql
CREATE TABLE health_issues (
    id TEXT PRIMARY KEY,                      -- 'dis_common_cold'
    name TEXT NOT NULL,                       -- 'Common Cold'
    overview TEXT NOT NULL,                   -- Description
    aliases TEXT[] DEFAULT '{}',              -- ['viral cold', 'head cold']
    severity_class TEXT,                      -- 'mild'|'moderate'|'severe'|'critical'
    baseline_product_ids TEXT[] DEFAULT '{}', -- Products EVERYONE gets
    baseline_remedy_ids TEXT[] DEFAULT '{}',  -- Remedies EVERYONE gets
    red_flag_ids TEXT[] DEFAULT '{}',         -- Danger signs to check
    status TEXT DEFAULT 'published'           -- 'draft'|'published'|'deprecated'
);
```

**Case 1 Usage:**
- User says "I have a cold"
- We match against `name` and `aliases`
- Once matched, we use `baseline_product_ids` and `baseline_remedy_ids` for recommendations

### 2. disease_symptoms (Link Table)

Links health issues to their symptoms with weight/importance.

```sql
CREATE TABLE disease_symptoms (
    id UUID PRIMARY KEY,
    disease_id TEXT REFERENCES health_issues(id),
    symptom_id TEXT REFERENCES symptoms(id),
    weight DECIMAL(3,2) DEFAULT 0.5,      -- 0.0-1.0, importance
    is_hallmark BOOLEAN DEFAULT FALSE,    -- Defining symptom? Ask first
    typical TEXT DEFAULT 'common',        -- 'common' | 'less_common'
    UNIQUE(disease_id, symptom_id)
);
```

**Case 1 Usage:**
- After identifying health issue, query this to get related symptoms
- Order by `is_hallmark DESC, weight DESC` to ask important symptoms first

**Example Data:**
```sql
INSERT INTO disease_symptoms VALUES
    (uuid(), 'dis_common_cold', 'sym_cough', 0.8, true, 'common'),
    (uuid(), 'dis_common_cold', 'sym_runny_nose', 0.7, true, 'common'),
    (uuid(), 'dis_common_cold', 'sym_sore_throat', 0.5, false, 'common');
```

### 3. symptoms (With Embedded Questions)

Symptoms with their follow-up questions embedded as JSONB.

```sql
CREATE TABLE symptoms (
    id TEXT PRIMARY KEY,                    -- 'sym_cough'
    name TEXT NOT NULL,                     -- 'Cough'
    overview TEXT NOT NULL,                 -- Description
    patient_phrases TEXT[] DEFAULT '{}',    -- How patients describe it
    synonyms TEXT[] DEFAULT '{}',           -- Medical terms
    questions JSONB DEFAULT '[]'            -- Embedded questions!
);
```

**Questions JSONB Structure:**
```json
[
    {
        "id": "q_duration",
        "text": "How long has this symptom been present?",
        "type": "duration",
        "units": "days",
        "required": true,
        "order": 1
    },
    {
        "id": "q_severity",
        "text": "How severe is it on a scale of 1-10?",
        "type": "scale_1_10",
        "required": true,
        "order": 2
    },
    {
        "id": "q_cough_type",
        "text": "Is the cough dry or producing mucus?",
        "type": "single_choice",
        "options": ["Dry", "Some mucus", "Lots of mucus"],
        "required": true,
        "order": 3
    }
]
```

**Case 1 Usage:**
- When user confirms they have a symptom, iterate through its questions
- LLM rephrases each question naturally
- Store answers in structured format

### 4. products

Products that can be recommended.

```sql
CREATE TABLE products (
    id TEXT PRIMARY KEY,                    -- 'prod_acetaminophen'
    name TEXT NOT NULL,                     -- 'Acetaminophen 500mg'
    formulation JSONB DEFAULT '[]',         -- Ingredients
    warnings TEXT[] DEFAULT '{}',           -- Safety warnings
    recommended_dosage TEXT,                -- '500mg every 6-8 hours'
    linked_symptoms JSONB DEFAULT '[]'      -- Symptom-specific recommendations
);
```

**linked_symptoms JSONB Structure:**
```json
[
    {
        "symptom_id": "sym_cough",
        "priority": 2,
        "notes": "For cough-related pain"
    },
    {
        "symptom_id": "sym_sore_throat",
        "priority": 1,
        "notes": "Primary use for throat pain"
    }
]
```

**Case 1 Usage:**
- Baseline products come from `health_issue.baseline_product_ids`
- Symptom-specific products come from `products.linked_symptoms`

### 5. remedies

Non-product recommendations (rest, diet, etc.).

```sql
CREATE TABLE remedies (
    id TEXT PRIMARY KEY,                    -- 'rem_rest'
    name TEXT NOT NULL,                     -- 'Rest'
    action_type TEXT NOT NULL,              -- 'rest'|'hydration'|'diet'|etc.
    instructions TEXT NOT NULL,             -- 'Get plenty of sleep'
    warnings TEXT[] DEFAULT '{}',
    linked_symptoms JSONB DEFAULT '[]'      -- Same format as products
);
```

### 6. chat_sessions

Persists conversation state.

```sql
CREATE TABLE chat_sessions (
    id UUID PRIMARY KEY,
    session_id TEXT UNIQUE NOT NULL,        -- Client-provided ID
    phase TEXT DEFAULT 'awaiting_issue',    -- Current conversation phase
    health_issue_id TEXT,                   -- Identified health issue
    symptoms_to_check TEXT[] DEFAULT '{}',  -- Ordered symptom IDs
    current_symptom_index INTEGER DEFAULT 0,
    current_question_index INTEGER DEFAULT 0,
    answers JSONB DEFAULT '{}',             -- Collected answers
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
```

**answers JSONB Structure:**
```json
{
    "sym_cough": {
        "confirmed": true,
        "q_duration": {"value": 3, "unit": "days"},
        "q_severity": 7,
        "q_cough_type": "Dry"
    },
    "sym_runny_nose": {
        "confirmed": true,
        "q_duration": {"value": 3, "unit": "days"}
    },
    "sym_sore_throat": {
        "confirmed": false
    }
}
```

## Query Patterns for Case 1

### Query 1: Find Health Issue by User Input

```sql
-- First try exact match
SELECT * FROM health_issues
WHERE LOWER(name) = LOWER('cold')
   OR LOWER('cold') = ANY(SELECT LOWER(unnest(aliases)));

-- If no exact match, try fuzzy
SELECT *, similarity(LOWER(name), LOWER('cold')) as score
FROM health_issues
WHERE similarity(LOWER(name), LOWER('cold')) > 0.3
ORDER BY score DESC
LIMIT 1;
```

### Query 2: Get Symptoms for Health Issue (Ordered)

```sql
SELECT
    s.*,
    ds.weight,
    ds.is_hallmark,
    ds.typical
FROM symptoms s
JOIN disease_symptoms ds ON s.id = ds.symptom_id
WHERE ds.disease_id = 'dis_common_cold'
ORDER BY
    ds.is_hallmark DESC,  -- Hallmark symptoms first
    ds.weight DESC;        -- Then by importance
```

**Result:**
| symptom | weight | is_hallmark | Order |
|---------|--------|-------------|-------|
| Cough | 0.80 | true | 1st |
| Runny Nose | 0.70 | true | 2nd |
| Sore Throat | 0.50 | false | 3rd |

### Query 3: Get Baseline Products

```sql
SELECT p.*
FROM products p
WHERE p.id = ANY(
    SELECT unnest(baseline_product_ids)
    FROM health_issues
    WHERE id = 'dis_common_cold'
);
```

### Query 4: Get Symptom-Specific Products

```sql
SELECT
    p.*,
    (link->>'priority')::int as priority,
    link->>'notes' as notes
FROM products p,
     jsonb_array_elements(p.linked_symptoms) as link
WHERE link->>'symptom_id' = 'sym_cough'
ORDER BY (link->>'priority')::int;
```

### Query 5: Save Session State

```sql
INSERT INTO chat_sessions (
    session_id,
    phase,
    health_issue_id,
    symptoms_to_check,
    current_symptom_index,
    answers
) VALUES (
    'user_abc_123',
    'checking_symptom',
    'dis_common_cold',
    ARRAY['sym_cough', 'sym_runny_nose', 'sym_sore_throat'],
    0,
    '{"sym_cough": {"confirmed": true, "q_severity": 7}}'::jsonb
)
ON CONFLICT (session_id) DO UPDATE SET
    phase = EXCLUDED.phase,
    current_symptom_index = EXCLUDED.current_symptom_index,
    answers = EXCLUDED.answers,
    updated_at = NOW();
```

## Complete Data Flow Example

```
User: "I have a cold"
        │
        ▼
┌─────────────────────────────────────────────────────────────────┐
│ Query 1: Find health issue                                      │
│ SELECT * FROM health_issues WHERE name ILIKE '%cold%'           │
│ → dis_common_cold                                               │
└─────────────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────────────┐
│ Query 2: Get symptoms                                           │
│ SELECT s.*, ds.* FROM symptoms s JOIN disease_symptoms ds ...   │
│ → [sym_cough, sym_runny_nose, sym_sore_throat]                  │
│   Each with embedded questions                                  │
└─────────────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────────────┐
│ Store in session:                                               │
│ {                                                               │
│   "session_id": "user_123",                                     │
│   "health_issue_id": "dis_common_cold",                         │
│   "symptoms_to_check": ["sym_cough", "sym_runny_nose", ...],    │
│   "current_symptom_index": 0,                                   │
│   "answers": {}                                                 │
│ }                                                               │
└─────────────────────────────────────────────────────────────────┘
        │
        ▼
Ask about first symptom: "Are you experiencing a cough?"
```
