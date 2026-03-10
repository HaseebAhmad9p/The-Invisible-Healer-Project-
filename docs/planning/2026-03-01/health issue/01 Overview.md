# 01 Overview - Health Issue

## Definition
A **health issue** is the problem/disease a person currently has and wants to resolve.
It is the main starting point of the Invisible Healer flow.

## Project Context (Current Focus)
This overview is for **Case 1**:
- The person **already knows** their health issue.
- The system first recognizes that health issue.
- Then the system provides guidance and solutions based on available knowledge.

## Why Health Issue Is Central
The health issue is the core user problem to solve.
Everything else in the system connects to it (relations, flow, recommendations, consultation, follow-up education).

## Core User Promise
For a recognized health issue, the system should always provide useful next steps:
- A prescription/recommendation path (remedies, products, medicine guidance).
- A doctor consultation path when needed.
- Ongoing Q&A so the user can keep asking and learning.

## Resolution Logic
1. If the system has enough knowledge for the health issue:
- Provide information + prescription/recommendation + explanation.

2. If the system cannot resolve confidently (or lacks coverage):
- Offer doctor consultation booking as a safe fallback.

In both cases, the user still gets value (information, direction, and next action).

## Knowledge and Information Principle
Each health issue should have detailed stored information inside the system.
This health-issue knowledge base powers:
- Recommendations
- Follow-up answers
- Educational exploration (learn-as-you-go style)

## Experience Intent
Invisible Healer should feel like:
- Guided support ("if you have this issue, here are your options")
- Actionable outcomes (prescription and/or consultation)
- Continuous learning (user can ask as many questions as needed)

Live video option is part of the broader experience and will be planned in later sections.

## Notes
- Main relations are now captured in `02 Relations.md`.
- Detailed relation docs are under `relations/`.
- Question behavior planning is under `questioning mechanism/`.
- Detailed flow design will be defined separately after this overview.
