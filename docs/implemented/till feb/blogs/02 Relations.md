# 02 Relations - Blogs

## Core Relations
- Blog -> category (`category_id`).
- Blog -> health issues (`health_issue_ids`).
- Blog -> symptoms (`symptom_ids`).
- Blog -> foods (`food_ids`).
- Blog -> products (`product_ids`).
- Blog -> remedies (`remedy_ids`).

## Runtime Usage
- Public blog endpoints only return `published + public` items.
- Blog relation fields are available for future context-aware linking in chat/catalog surfaces.
