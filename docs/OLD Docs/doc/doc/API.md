# API Documentation

The Invisible Healer REST API documentation.

## Base URL

- Development: `http://localhost:8000`
- Production: `https://api.theinvisiblehealer.com`

## Authentication

Admin endpoints require the `ADMIN_ENABLED=true` environment variable. Future versions will implement JWT authentication via Supabase Auth.

## Rate Limiting

- Chat endpoints: 20 requests/minute per IP
- Admin endpoints: No rate limiting (internal use)

---

## Health Check Endpoints

### GET /health
Basic health check.

**Response:**
```json
{
  "status": "ok"
}
```

### GET /health/db
Database connectivity check.

**Response:**
```json
{
  "status": "ok",
  "database": "connected",
  "categories_count": 5
}
```

### GET /health/cache
LLM cache statistics.

**Response:**
```json
{
  "status": "ok",
  "cache": {
    "memory_entries": 150,
    "db_entries": 500,
    "hit_rate": 0.85
  }
}
```

---

## Chat API (v1)

### POST /api/v1/chat/message
Send a message to the health chatbot.

**Request Body:**
```json
{
  "session_id": "uuid-session-id",
  "message": "I have a headache",
  "case": 1
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| session_id | string | Yes | Unique session identifier |
| message | string | Yes | User's message |
| case | integer | No | Case type (1 or 2) |

**Response:**
```json
{
  "response": {
    "message": "I understand you're experiencing a headache. Let me ask a few questions...",
    "phase": "questioning",
    "symptom": {
      "id": "sym_headache",
      "name": "Headache"
    },
    "question": {
      "id": "q1",
      "text": "How severe is your headache?",
      "type": "scale_1_10"
    }
  }
}
```

### GET /api/v1/chat/history/{session_id}
Get chat history for a session.

**Response:**
```json
{
  "session_id": "uuid",
  "turns": [
    {
      "count": 1,
      "role": "user",
      "content": "I have a headache",
      "timestamp": "2024-01-15T10:30:00Z"
    },
    {
      "count": 1,
      "role": "assistant",
      "content": "I understand...",
      "timestamp": "2024-01-15T10:30:01Z"
    }
  ]
}
```

---

## Admin API

All admin endpoints are prefixed with `/admin`.

### Common Response Format

**Success:**
```json
{
  "id": "entity_id",
  "name": "Entity Name",
  "metadata": {
    "version": 1,
    "last_updated": "2024-01-15T10:30:00Z"
  }
}
```

**Error:**
```json
{
  "detail": {
    "message": "Error description"
  }
}
```

---

## Health Issues

### GET /admin/health-issues
List all health issues.

**Response:** `HealthIssue[]`

### GET /admin/health-issues/{id}
Get a single health issue.

### POST /admin/health-issues
Create a health issue.

**Request Body:**
```json
{
  "id": "hi_migraine",
  "name": "Migraine",
  "category_id": "cat_neurological",
  "overview": "A migraine is a headache that can cause severe...",
  "aliases": ["sick headache"],
  "severity_class": "moderate",
  "red_flag_ids": ["rf_sudden_severe_headache"],
  "baseline_product_ids": [],
  "baseline_remedy_ids": ["rem_dark_room"],
  "status": "draft"
}
```

### PUT /admin/health-issues/{id}
Update a health issue.

### DELETE /admin/health-issues/{id}
Delete a health issue.

---

## Symptoms

### GET /admin/symptoms
List all symptoms.

### GET /admin/symptoms/{id}
Get a single symptom with embedded questions.

**Response:**
```json
{
  "id": "sym_headache",
  "name": "Headache",
  "overview": "Pain in the head region...",
  "category_id": "cat_neurological",
  "patient_phrases": ["my head hurts", "head is pounding"],
  "synonyms": ["cephalgia"],
  "baseline_priority": 1,
  "questions": [
    {
      "id": "q1",
      "text": "How severe is your headache?",
      "type": "scale_1_10",
      "options": [],
      "help_text": "1 is barely noticeable, 10 is unbearable",
      "required": true,
      "order": 1
    }
  ],
  "metadata": {
    "version": 1,
    "last_updated": "2024-01-15T10:30:00Z"
  }
}
```

### POST /admin/symptoms
Create a symptom.

### PUT /admin/symptoms/{id}
Update a symptom.

### DELETE /admin/symptoms/{id}
Delete a symptom.

### Reverse Lookups

#### GET /admin/symptoms/{id}/linked-products
Get products linked to a symptom.

#### GET /admin/symptoms/{id}/linked-remedies
Get remedies linked to a symptom.

#### GET /admin/symptoms/{id}/linked-red-flags
Get red flags linked to a symptom.

---

## Categories

### GET /admin/categories
List all categories.

### POST /admin/categories
Create a category.

**Request Body:**
```json
{
  "id": "cat_respiratory",
  "name": "Respiratory",
  "description": "Conditions affecting breathing and lungs",
  "status": "active"
}
```

### PUT /admin/categories/{id}
Update a category.

### DELETE /admin/categories/{id}
Delete a category.

---

## Red Flags

### GET /admin/red-flags
List all red flags.

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| symptom_id | string | Filter by linked symptom |

### POST /admin/red-flags
Create a red flag.

**Request Body:**
```json
{
  "id": "rf_chest_pain_breathing",
  "name": "Chest pain with difficulty breathing",
  "category_id": "cat_cardiovascular",
  "urgency": "emergency",
  "message": "Seek immediate medical attention. Call emergency services.",
  "triggers": [
    {"condition": "chest_pain", "operator": "AND", "value": "difficulty_breathing"}
  ],
  "linked_symptoms": [
    {"symptom_id": "sym_chest_pain", "priority": 1}
  ]
}
```

---

## Products

### GET /admin/products
List all products.

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| category_id | string | Filter by category |
| symptom_id | string | Filter by linked symptom |

### POST /admin/products
Create a product.

**Request Body:**
```json
{
  "id": "prod_ibuprofen_200",
  "name": "Ibuprofen 200mg",
  "category_id": "cat_pain_relief",
  "brand": "Generic",
  "npn": "12345678",
  "formulation": [
    {"ingredient": "ibuprofen", "amount": "200", "unit": "mg"}
  ],
  "warnings": ["Do not use if allergic to NSAIDs"],
  "recommended_dosage": "1-2 tablets every 4-6 hours",
  "duration_of_use": "Do not use for more than 10 days",
  "directions": "Take with food or milk",
  "flags": {
    "educational_only": false,
    "rx_reference": false
  },
  "linked_symptoms": [
    {"symptom_id": "sym_headache", "priority": 1}
  ]
}
```

---

## Remedies

### GET /admin/remedies
List all remedies.

### POST /admin/remedies
Create a remedy.

**Request Body:**
```json
{
  "id": "rem_cold_compress",
  "name": "Cold Compress",
  "category_id": "cat_topical",
  "action_type": "topical",
  "instructions": "Apply a cold pack wrapped in a towel to the affected area",
  "dosage_amount": "15-20 minutes",
  "duration": "Every 2-3 hours as needed",
  "warnings": ["Do not apply ice directly to skin"],
  "linked_symptoms": [
    {"symptom_id": "sym_headache", "priority": 2}
  ]
}
```

---

## Foods

### GET /admin/foods
List all foods.

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| category_id | string | Filter by food category |

### POST /admin/foods
Create a food.

**Request Body:**
```json
{
  "id": "food_ginger",
  "name": "Ginger",
  "category_id": "fcat_spices",
  "overview": "Ginger is a flowering plant with medicinal properties...",
  "benefits": ["Anti-inflammatory", "Helps with nausea"],
  "risks": ["May interact with blood thinners"],
  "nutritional_context": {
    "anti_inflammatory": true,
    "heating": true
  },
  "preparation_tips": "Can be used fresh, dried, or as a tea",
  "serving_suggestions": "Add to smoothies or brew as tea",
  "tags": ["anti-inflammatory", "digestive"],
  "aliases": ["ginger root"],
  "image_url": "https://storage.example.com/foods/ginger.jpg",
  "status": "published",
  "linked_symptoms": [
    {"symptom_id": "sym_nausea", "relationship_type": "helps", "priority": 1}
  ]
}
```

---

## Food Categories

### GET /admin/food-categories
List all food categories.

### POST /admin/food-categories
Create a food category.

**Request Body:**
```json
{
  "id": "fcat_vegetables",
  "name": "Vegetables",
  "description": "Fresh and cooked vegetables",
  "icon": "carrot",
  "display_order": 1,
  "status": "active"
}
```

---

## Blog Posts

### GET /admin/blog-posts
List all blog posts.

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| status | string | Filter by status (draft/published/archived) |
| category_id | string | Filter by category |
| q | string | Search in title/content |

### POST /admin/blog-posts
Create a blog post.

**Request Body:**
```json
{
  "id": "blog_understanding_migraines",
  "title": "Understanding Migraines: Causes, Symptoms, and Relief",
  "slug": "understanding-migraines",
  "excerpt": "Learn about the causes of migraines and how to find relief.",
  "content_md": "# Understanding Migraines\n\nMigraines are...",
  "cover_image_url": "https://storage.example.com/blog/migraines.jpg",
  "status": "draft",
  "visibility": "public",
  "category_id": "cat_neurological",
  "health_issue_ids": ["hi_migraine"],
  "symptom_ids": ["sym_headache"],
  "food_ids": ["food_ginger"],
  "product_ids": [],
  "remedy_ids": ["rem_dark_room"],
  "tags": ["migraine", "headache", "pain relief"],
  "reading_time_minutes": 8,
  "seo_title": "Understanding Migraines | The Invisible Healer",
  "seo_description": "Comprehensive guide to migraine causes and relief",
  "sources": [
    {
      "title": "Migraine - Mayo Clinic",
      "publisher": "Mayo Clinic",
      "url": "https://www.mayoclinic.org/diseases-conditions/migraine",
      "date": "2024"
    }
  ],
  "medical_disclaimer": "This content is for educational purposes only..."
}
```

### POST /admin/blog-posts/{id}/publish
Publish a blog post.

### POST /admin/blog-posts/{id}/unpublish
Unpublish a blog post.

---

## Videos

### GET /admin/videos
List all videos.

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| status | string | Filter by status |
| category_id | string | Filter by category |
| source_type | string | Filter by source (youtube/vimeo/self_hosted) |
| q | string | Search in title/description |

### POST /admin/videos
Create a video.

**Request Body:**
```json
{
  "id": "vid_migraine_relief",
  "title": "5 Natural Ways to Relieve Migraine Pain",
  "slug": "migraine-relief-tips",
  "description": "Learn natural techniques for migraine relief",
  "source_type": "youtube",
  "source_url": "https://www.youtube.com/watch?v=example",
  "embed_url": "https://www.youtube.com/embed/example",
  "thumbnail_url": "https://img.youtube.com/vi/example/maxresdefault.jpg",
  "duration_seconds": 480,
  "transcript_text": "In this video, we'll explore...",
  "status": "draft",
  "category_id": "cat_neurological",
  "health_issue_ids": ["hi_migraine"],
  "symptom_ids": ["sym_headache"],
  "tags": ["migraine", "natural remedies"]
}
```

### POST /admin/videos/{id}/publish
Publish a video.

### POST /admin/videos/{id}/unpublish
Unpublish a video.

---

## Doctors

### GET /admin/doctors
List all doctors.

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| status | string | Filter by status (active/inactive) |
| is_featured | boolean | Filter featured doctors |
| specialty_category_id | string | Filter by specialty |
| q | string | Search in name/bio |

### POST /admin/doctors
Create a doctor profile.

**Request Body:**
```json
{
  "id": "doc_smith_john",
  "full_name": "Dr. John Smith",
  "display_name": "Dr. Smith",
  "photo_url": "https://storage.example.com/doctors/smith.jpg",
  "credentials": "MD, FACP",
  "bio": "Dr. Smith is a board-certified internist with 15 years of experience...",
  "specialty_category_ids": ["cat_internal_medicine"],
  "health_issue_ids": ["hi_migraine", "hi_hypertension"],
  "languages": ["English", "Spanish"],
  "country": "USA",
  "city": "New York",
  "consultation_modes": ["online", "in_person"],
  "consultation_fee_note": "Fees vary by insurance",
  "booking_url": "https://booking.example.com/dr-smith",
  "license_number": "NY12345",
  "license_region": "New York",
  "years_experience": 15,
  "status": "active",
  "is_featured": true,
  "sort_order": 1
}
```

### POST /admin/doctors/{id}/activate
Activate a doctor profile.

### POST /admin/doctors/{id}/deactivate
Deactivate a doctor profile.

### POST /admin/doctors/{id}/toggle-featured
Toggle featured status.

---

## Consultation Requests

### GET /admin/consultations
List all consultation requests.

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| status | string | Filter by status (new/triaged/scheduled/closed/spam) |
| doctor_id | string | Filter by assigned doctor |
| category_id | string | Filter by category |
| health_issue_id | string | Filter by health issue |
| q | string | Search in notes |
| from_date | string | Filter from date (ISO format) |
| to_date | string | Filter to date (ISO format) |
| mask_pii | boolean | Mask email/phone in response |

### GET /admin/consultations/{id}
Get a consultation request.

### GET /admin/consultations/by-public-id/{public_id}
Get a consultation by public ID (e.g., CONS-8F2K9Q).

### POST /admin/consultations
Create a consultation request.

**Request Body:**
```json
{
  "status": "new",
  "preferred_contact_method": "email",
  "name": "Jane Doe",
  "email": "jane@example.com",
  "phone": "+1234567890",
  "timezone": "America/New_York",
  "preferred_datetime": "2024-01-20T14:00:00Z",
  "notes": "I've been experiencing frequent headaches...",
  "category_id": "cat_neurological",
  "health_issue_id": "hi_migraine",
  "symptom_ids": ["sym_headache"],
  "doctor_id": "doc_smith_john",
  "consent_to_store_data": true,
  "internal_notes": ""
}
```

### POST /admin/consultations/{id}/set-status
Update consultation status.

**Request Body:**
```json
{
  "new_status": "triaged"
}
```

### PATCH /admin/consultations/{id}/internal-notes
Update internal notes.

**Request Body:**
```json
{
  "internal_notes": "Contacted patient, scheduled for Monday"
}
```

---

## File Uploads

### POST /admin/uploads/food-image
Upload a food image.

**Form Data:**
| Field | Type | Description |
|-------|------|-------------|
| file | File | Image file (JPEG, PNG, GIF, WebP, max 5MB) |
| food_id | string | Optional food ID for naming |

**Response:**
```json
{
  "url": "https://storage.example.com/food-images/food_ginger.jpg",
  "filename": "food_ginger.jpg"
}
```

### DELETE /admin/uploads/food-image/{filename}
Delete a food image.

### POST /admin/uploads/blog-cover
Upload a blog cover image.

### DELETE /admin/uploads/blog-cover/{filename}
Delete a blog cover image.

### POST /admin/uploads/video-thumbnail
Upload a video thumbnail.

### DELETE /admin/uploads/video-thumbnail/{filename}
Delete a video thumbnail.

### POST /admin/uploads/doctor-photo
Upload a doctor photo.

### DELETE /admin/uploads/doctor-photo/{filename}
Delete a doctor photo.

---

## Links (Legacy)

### GET /admin/links/disease-symptoms
Get all disease-symptom links.

**Response:**
```json
[
  {
    "id": "uuid",
    "disease_id": "hi_migraine",
    "symptom_id": "sym_headache",
    "weight": 0.9,
    "is_hallmark": true,
    "typical": "common"
  }
]
```

---

## Error Codes

| Code | Description |
|------|-------------|
| 400 | Bad Request - Invalid input data |
| 404 | Not Found - Resource doesn't exist |
| 409 | Conflict - Duplicate ID or constraint violation |
| 422 | Validation Error - Pydantic validation failed |
| 429 | Too Many Requests - Rate limit exceeded |
| 500 | Internal Server Error |

## Pagination

Currently, all list endpoints return all records. Future versions will implement cursor-based pagination:

```json
{
  "data": [...],
  "next_cursor": "abc123",
  "has_more": true
}
```
