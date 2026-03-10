# 02 Relations - Remedies

## Core Relations
- Remedy <- Symptom via `symptom.linked_remedies`.
- Remedy <- Health issue baseline (`baseline_remedy_ids`).
- Remedy <- Disease-symptom remedy docs (`doc_remedy_chunks.remedy_id`).
- Remedy <- Blog links (`blog_post.remedy_ids`).

## Usage Relations
- Included in recommendation output with symptom/condition rationale.
- Follow-up can explain remedy details and health-issue relationship.
