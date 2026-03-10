# API Routes Reference

Complete inventory of all API routes in The Invisible Healer project.

**Total Routes: 123**
- Public API: 19 routes
- Admin API: 87 routes
- LLM Router: 17 routes

---

## Public API Routes (19)

Base path: `/api/v1`

### Health Issues (2 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health-issues` | List health issues with optional search (`q`) and limit |
| GET | `/health-issues/{issue_id}` | Get health issue details with symptoms, products, remedies, foods |

**Key File**: `backend/app/api/v1/health_issues.py`

---

### Catalog - Symptoms (2 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/symptoms` | List symptoms with optional search and filtering |
| GET | `/symptoms/{symptom_id}` | Get symptom details |

**Key File**: `backend/app/api/v1/catalog.py`

---

### Catalog - Remedies (2 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/remedies` | List remedies with optional search and filtering |
| GET | `/remedies/{remedy_id}` | Get remedy details |

**Key File**: `backend/app/api/v1/catalog.py`

---

### Catalog - Products (2 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/products` | List products with optional search and filtering |
| GET | `/products/{product_id}` | Get product details |

**Key File**: `backend/app/api/v1/catalog.py`

---

### Catalog - Categories (2 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/categories` | List categories with optional search and filtering |
| GET | `/categories/{category_id}` | Get category details |

**Key File**: `backend/app/api/v1/catalog.py`

---

### Catalog - Foods (2 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/foods` | List foods with optional search and filtering |
| GET | `/foods/{food_id}` | Get food details |

**Key File**: `backend/app/api/v1/catalog.py`

---

### Chat (3 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/chat/message` | Send a message in chat (rate limited) |
| GET | `/chat/prescription/{session_id}` | Get prescription preview for a session |
| GET | `/chat/history` | Get chat history for a session |

**Key File**: `backend/app/api/v1/chat.py`, `backend/app/api/v1/chat_history.py`

---

### Blogs (2 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/blogs` | List published blog posts with search and filtering |
| GET | `/blogs/{post_identifier}` | Get blog post by ID or slug |

**Key File**: `backend/app/api/v1/blogs.py`

---

### Docs (2 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/docs/resolve` | Resolve document by path or doc_id query |
| GET | `/docs/{doc_path:path}` | Get document by path |

**Key File**: `backend/app/api/v1/docs.py`

---

## Admin API Routes (87)

Base path: `/admin`

All admin routes require authentication.

### Health Issues (5 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/health-issues` | List all health issues |
| GET | `/admin/health-issues/{entity_id}` | Get health issue with related symptoms and foods |
| POST | `/admin/health-issues` | Create new health issue |
| PUT | `/admin/health-issues/{entity_id}` | Update health issue |
| DELETE | `/admin/health-issues/{entity_id}` | Delete health issue |

**Key File**: `backend/app/admin/routes/health_issues.py`

---

### Categories (5 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/categories` | List all categories |
| GET | `/admin/categories/{entity_id}` | Get category details |
| POST | `/admin/categories` | Create new category |
| PUT | `/admin/categories/{entity_id}` | Update category |
| DELETE | `/admin/categories/{entity_id}` | Delete category |

**Key File**: `backend/app/admin/routes/categories.py`

---

### Symptoms (8 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/symptoms` | List all symptoms |
| GET | `/admin/symptoms/{entity_id}` | Get symptom details |
| POST | `/admin/symptoms` | Create new symptom |
| PUT | `/admin/symptoms/{entity_id}` | Update symptom |
| DELETE | `/admin/symptoms/{entity_id}` | Delete symptom |
| GET | `/admin/symptoms/{entity_id}/linked-products` | Get products linked to symptom |
| GET | `/admin/symptoms/{entity_id}/linked-remedies` | Get remedies linked to symptom |
| GET | `/admin/symptoms/{entity_id}/linked-red-flags` | Get red flags linked to symptom |

**Key File**: `backend/app/admin/routes/symptoms.py`

---

### Red Flags (5 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/red-flags` | List red flags with category/symptom filtering |
| GET | `/admin/red-flags/{entity_id}` | Get red flag details |
| POST | `/admin/red-flags` | Create new red flag |
| PUT | `/admin/red-flags/{entity_id}` | Update red flag |
| DELETE | `/admin/red-flags/{entity_id}` | Delete red flag |

**Key File**: `backend/app/admin/routes/red_flags.py`

---

### Remedies (5 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/remedies` | List remedies with category/symptom filtering |
| GET | `/admin/remedies/{entity_id}` | Get remedy details |
| POST | `/admin/remedies` | Create new remedy |
| PUT | `/admin/remedies/{entity_id}` | Update remedy |
| DELETE | `/admin/remedies/{entity_id}` | Delete remedy |

**Key File**: `backend/app/admin/routes/remedies.py`

---

### Products (5 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/products` | List products with category/symptom filtering |
| GET | `/admin/products/{entity_id}` | Get product details |
| POST | `/admin/products` | Create new product |
| PUT | `/admin/products/{entity_id}` | Update product |
| DELETE | `/admin/products/{entity_id}` | Delete product |

**Key File**: `backend/app/admin/routes/products.py`

---

### Foods (5 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/foods` | List foods with symptom links |
| GET | `/admin/foods/{entity_id}` | Get food details |
| POST | `/admin/foods` | Create new food |
| PUT | `/admin/foods/{entity_id}` | Update food |
| DELETE | `/admin/foods/{entity_id}` | Delete food |

**Key File**: `backend/app/admin/routes/foods.py`

---

### Food Categories (5 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/food-categories` | List food categories |
| GET | `/admin/food-categories/{entity_id}` | Get food category details |
| POST | `/admin/food-categories` | Create food category |
| PUT | `/admin/food-categories/{entity_id}` | Update food category |
| DELETE | `/admin/food-categories/{entity_id}` | Delete food category |

**Key File**: `backend/app/admin/routes/food_categories.py`

---

### Blog Posts (7 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/blog-posts` | List blog posts with filters (status, category, search) |
| GET | `/admin/blog-posts/{entity_id}` | Get blog post details |
| POST | `/admin/blog-posts` | Create new blog post |
| PUT | `/admin/blog-posts/{entity_id}` | Update blog post |
| DELETE | `/admin/blog-posts/{entity_id}` | Delete blog post |
| POST | `/admin/blog-posts/{entity_id}/publish` | Publish blog post |
| POST | `/admin/blog-posts/{entity_id}/unpublish` | Unpublish blog post (set to draft) |

**Key File**: `backend/app/admin/routes/blog_posts.py`

---

### Videos (7 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/videos` | List videos with filters (status, category, source_type, search) |
| GET | `/admin/videos/{entity_id}` | Get video details |
| POST | `/admin/videos` | Create new video |
| PUT | `/admin/videos/{entity_id}` | Update video |
| DELETE | `/admin/videos/{entity_id}` | Delete video |
| POST | `/admin/videos/{entity_id}/publish` | Publish video |
| POST | `/admin/videos/{entity_id}/unpublish` | Unpublish video (set to draft) |

**Key File**: `backend/app/admin/routes/videos.py`

---

### Doctors (8 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/doctors` | List doctors with filters (status, featured, specialty, search) |
| GET | `/admin/doctors/{entity_id}` | Get doctor details |
| POST | `/admin/doctors` | Create new doctor |
| PUT | `/admin/doctors/{entity_id}` | Update doctor |
| DELETE | `/admin/doctors/{entity_id}` | Delete doctor |
| POST | `/admin/doctors/{entity_id}/activate` | Activate doctor |
| POST | `/admin/doctors/{entity_id}/deactivate` | Deactivate doctor |
| POST | `/admin/doctors/{entity_id}/toggle-featured` | Toggle featured status |

**Key File**: `backend/app/admin/routes/doctors.py`

---

### Consultations (8 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/consultations` | List consultations with filters (status, doctor, category, health_issue, date range) |
| GET | `/admin/consultations/{entity_id}` | Get consultation details |
| GET | `/admin/consultations/by-public-id/{public_request_id}` | Get consultation by public ID |
| POST | `/admin/consultations` | Create new consultation request |
| PUT | `/admin/consultations/{entity_id}` | Update consultation request |
| DELETE | `/admin/consultations/{entity_id}` | Delete consultation request |
| POST | `/admin/consultations/{entity_id}/set-status` | Update consultation status |
| PATCH | `/admin/consultations/{entity_id}/internal-notes` | Update internal notes |

**Key File**: `backend/app/admin/routes/consultations.py`

---

### Uploads (8 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/admin/uploads/food-image` | Upload food image |
| DELETE | `/admin/uploads/food-image/{filename}` | Delete food image |
| POST | `/admin/uploads/blog-cover` | Upload blog cover image |
| DELETE | `/admin/uploads/blog-cover/{filename}` | Delete blog cover image |
| POST | `/admin/uploads/video-thumbnail` | Upload video thumbnail |
| DELETE | `/admin/uploads/video-thumbnail/{filename}` | Delete video thumbnail |
| POST | `/admin/uploads/doctor-photo` | Upload doctor profile photo |
| DELETE | `/admin/uploads/doctor-photo/{filename}` | Delete doctor photo |

**Key File**: `backend/app/admin/routes/uploads.py`

---

### Links (2 routes)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/links/disease-symptoms` | List disease-symptom relationships |
| PUT | `/admin/links/disease-symptoms` | Replace all disease-symptom relationships |

**Key File**: `backend/app/admin/routes/links.py`

---

## LLM Router Routes (17)

Internal routing for follow-up questions in chat. Not HTTP routes, but logical routes for data retrieval.

**Key Files**:
- `backend/app/services/chat/llm_router/` - LLM Router package
  - `routes.py` - Route definitions
  - `routing.py` - Routing logic (rule-based + LLM)
  - `fetchers.py` - Data fetchers
  - `formatters.py` - Response formatting with citations
- `backend/app/services/chat/followup_pipeline.py` - Enhanced pipeline with citations

### Information Routes

| Route Key | Description | Requires |
|-----------|-------------|----------|
| `condition_overview` | General info about the health condition | - |
| `symptom_overview` | Basic information about a symptom | `symptom_name` |
| `symptom_disease_relationship` | Why a symptom is linked to the condition | `symptom_name` |

### Product Routes

| Route Key | Description | Requires |
|-----------|-------------|----------|
| `baseline_products` | List all baseline/recommended products | - |
| `product_disease_relationship` | How a product helps the condition | `product_name` |
| `product_details` | Dosage, warnings, ingredients | `product_name` |
| `product_ingredients_list` | All ingredients with brief benefits | `product_name` |
| `specific_ingredient_benefit` | Detailed info about one ingredient | `product_name`, `ingredient_name` |
| `product_symptom_relationship` | How product helps a SPECIFIC symptom | `product_name`, `symptom_name` |

### Remedy Routes

| Route Key | Description | Requires |
|-----------|-------------|----------|
| `baseline_remedies` | List all baseline/recommended remedies | - |
| `remedy_details` | Instructions, warnings, duration | `remedy_name` |
| `remedy_disease_relationship` | Why remedy is recommended for condition | `remedy_name` |

### Safety & Dietary Routes

| Route Key | Description | Requires |
|-----------|-------------|----------|
| `red_flags` | Warning signs requiring medical attention | - |
| `food_recommendations` | Foods to eat or avoid | - |

### Session Routes

| Route Key | Description | Requires |
|-----------|-------------|----------|
| `confirmed_symptoms_list` | List confirmed symptoms from assessment | - |
| `reset_session` | Reset the conversation | - |
| `unknown` | Fallback when question doesn't match | - |

---

## HTTP Method Summary

| Method | Count | Usage |
|--------|-------|-------|
| GET | 51 | Listing and retrieval |
| POST | 39 | Creation, actions, uploads |
| PUT | 20 | Full updates |
| DELETE | 10 | Deletions |
| PATCH | 1 | Partial updates |
| **Total** | **121** | |

---

## Route Categories Summary

| Category | Count |
|----------|-------|
| **Public API** | **19** |
| - Health Issues | 2 |
| - Catalog (Symptoms, Remedies, Products, Categories, Foods) | 10 |
| - Chat | 3 |
| - Blogs | 2 |
| - Docs | 2 |
| **Admin API** | **87** |
| - Health Issues | 5 |
| - Categories | 5 |
| - Symptoms | 8 |
| - Red Flags | 5 |
| - Remedies | 5 |
| - Products | 5 |
| - Foods | 5 |
| - Food Categories | 5 |
| - Blog Posts | 7 |
| - Videos | 7 |
| - Doctors | 8 |
| - Consultations | 8 |
| - Uploads | 8 |
| - Links | 2 |
| - Lookups | 4 |
| **LLM Router** | **17** |
| - Information | 3 |
| - Products | 6 |
| - Remedies | 3 |
| - Safety & Dietary | 2 |
| - Session | 3 |
| **GRAND TOTAL** | **123** |

---

## Related Documentation

- [LLM Router System](./LLM-ROUTER.md) - Detailed LLM routing documentation
- [Recommendation Builder](./RECOMMENDATION-BUILDER.md) - 4-layer recommendation architecture
- [Data Relationships](./DATA-RELATIONSHIPS.md) - Entity relationships and data paths
