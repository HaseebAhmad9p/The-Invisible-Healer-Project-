# 02 Relations - Health Issue

## Purpose
Define the main relationship model of a health issue before we go into detailed flow, SOPs, and rule-level behavior.

## Main Relations (Level 1)
The health issue has primary relations with:
- Symptoms
- Products
- Remedies
- Doctors (indirect/reverse-side relation)

## Folder Structure (Current)
- `relations/`
- `relations/symptoms/`
- `relations/products/`
- `relations/remedies/`
- `relations/doctors/`
- `questioning mechanism/`

This structure allows us to plan each relation independently while keeping health issue as the root context.

## Relation Model Summary

### 1) Health Issue -> Symptoms
- A health issue is linked with one or more symptoms.
- Symptoms help qualify the user's condition and drive question flow.
- This is a core direct relation.
- Example: diabetes may include frequent urination, frequent thirst, weight loss, neuropathy.
- Symptom planning includes:
  - general symptom behavior
  - symptom-to-health-issue causation relation
  - symptom-to-product and symptom-to-remedy mapping
  - ingredient-level reasoning for symptom relief

### 2) Health Issue -> Products
- A health issue is linked with product recommendations.
- Products can appear as baseline recommendations and/or symptom-context recommendations.
- This is a core direct relation from planning perspective.

### 3) Health Issue -> Remedies
- A health issue is linked with remedy recommendations.
- Remedies can be baseline and/or symptom-context based.
- This is a core direct relation from planning perspective.

### 4) Doctor <-> Health Issue (Doctor-Side Ownership)
- Health issue does not directly own doctor records.
- A doctor can be related to many health issues.
- From system behavior, health issue can still surface doctor options through doctor-to-health-issue mappings.

## Important Note
These are only top-level relation boxes.
Each relation will later contain:
- Sub-relations
- Detailed boxes/structures
- Rules and regulations
- SOP requirements

## Next Expansion Plan
Detailed planning will be added for each relation in dedicated sections/files:
1. Health Issue <-> Symptoms (rules + question logic)
2. Health Issue <-> Products (rules + prescription logic)
3. Health Issue <-> Remedies (rules + recommendation logic)
4. Doctor <-> Health Issue mapping (consultation handoff logic)

## Placeholder for SOP Layer
To be defined later:
- Data ownership SOP
- Validation SOP
- Publishing SOP
- Safety and escalation SOP
- Fallback SOP when system cannot resolve

## Links
- Relation overview: `relations/01 Overview.md`
- Symptoms relation: `relations/symptoms/01 Overview.md`
- Symptoms data + causation: `relations/symptoms/02 Data and Causation.md`
- Symptoms to product/remedy: `relations/symptoms/03 Symptom to Product and Remedy.md`
- Question flow behavior: `questioning mechanism/01 Questioning Mechanism.md`
