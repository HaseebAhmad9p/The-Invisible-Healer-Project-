# API Folder

This folder is the namespace package for the public API.

## What this folder owns

- public API versioning structure
- route package organization

## Current layout

- `__init__.py`: package marker
- `v1/`: active public API version mounted under `/api/v1`

## How it works

`main.py` imports the routers from `api/v1` and mounts them under the `/api/v1` prefix. This folder does not hold endpoint logic itself; it keeps the public API versioned and organized.
