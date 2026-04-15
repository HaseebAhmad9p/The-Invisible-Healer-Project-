# Followup Folder

This folder handles follow-up questions after the main recommendation phase.

## Main files

- `pipeline.py`: the main follow-up pipeline
- `doc_resolver.py`: extracts relevant text snippets and entity mentions from stored content

## How this folder works

1. Build a compact session state for the follow-up turn.
2. Resolve which entities the user is talking about.
3. Plan one or more follow-up routes.
4. Fetch supporting data from orchestrator datasets and document fields.
5. Format the answer directly or with LLM-assisted wording.
6. Return citations or context snippets when available.

## What this folder is good at

- answering post-recommendation questions
- grounding answers in stored docs and entity content
- keeping replies focused instead of re-running the entire intake flow

This folder is the post-recommendation question-answering pipeline.
