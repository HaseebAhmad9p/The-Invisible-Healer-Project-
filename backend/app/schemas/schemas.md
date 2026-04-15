# Schemas Folder

This folder contains the public request and response models used by the API layer.

## Main files

- `auth.py`: auth request and response models
- `chat.py`: chat request, turn, response, and prescription preview models
- `chat_history.py`: history list and session update models
- `category.py`: category payload and response models
- `questionnaire.py`: questionnaire and question models
- `red_flag.py`: red flag models
- `admin/`: separate admin schema package

## What this folder owns

- validation of incoming API payloads
- response shaping for public endpoints
- shared typed contracts between routers and services

## How this folder works

1. Routers accept incoming JSON into these models.
2. Services return structured data.
3. Routers serialize that data back through schema models for consistent responses.

This folder defines the public data contracts of the backend.
