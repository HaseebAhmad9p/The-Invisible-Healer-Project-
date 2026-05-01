# 02 Relations - Product

## Core Relations
- Product <- Symptom via `symptom.linked_products`.
- Product <- Health issue baseline (`baseline_product_ids`).
- Product <- Disease-symptom ingredient docs (`doc_ingredient_chunks.product_id`).
- Product <- Question-branch decisions (`question_product_decisions`).
- Product <- Blog links (`blog_post.product_ids`).

## Usage Relations
- Appears in prescription preview as baseline and/or symptom-targeted product.
- Ingredient-level rationale can be shown in follow-up and preview contexts.
