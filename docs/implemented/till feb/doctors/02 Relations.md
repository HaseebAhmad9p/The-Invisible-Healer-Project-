# 02 Relations - Doctors

## Core Relations
- Doctor -> health issues (`health_issue_ids`).
- Doctor -> categories (`specialty_category_ids`).
- Doctor -> consultation requests (`doctor_id` in consultation requests).

## Runtime Relation to Health Issue
- Prescription preview selects a recommended doctor using active status + issue match + featured/sort ranking.
- Health issue does not own doctors directly; mapping is doctor-side.
