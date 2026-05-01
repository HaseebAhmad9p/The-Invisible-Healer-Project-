# 02 Relations - Symptoms

## Core Relations
- Symptom <-> Health Issue via `disease_symptoms`.
- Symptom -> linked products (`linked_products`).
- Symptom -> linked remedies (`linked_remedies`).
- Symptom <- red flags (reverse lookup by linked symptom).

## Questioning Relation
- Disease-symptom link holds question definitions and branching.
- Symptom presence confirmation + question answers feed recommendation logic.
