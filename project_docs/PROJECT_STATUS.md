# CollabDocs — Project Status

Last updated: 2026-12-13

This status supersedes the earlier setup handover. The root [README](../README.md) and current source are the user-facing references.

## Project snapshot

- **Project:** API-only collaborative document backend.
- **Stack:** Django, Django REST Framework, PostgreSQL, Postman.
- **Apps:** `accounts`, `workspaces`, `documents`, `comments`, and `tags`.
- **Required endpoint collection:** 17 request entries in `CollabDocs.postman_collection.json`.
- **Comment list filter:** `document` is canonical per the assignment; the API also accepts `document_id`.

## Verification reported by the project owner

- Postman Collection Runner: 17/17 request entries passed, with zero failures or errors.
- Transaction rollback regression test: passed.
- Document `post_save` audit entries: verified for both creation and update.
- Request logging: verified for successful and unsuccessful responses.
- Workspace summary: verified with `member_count=2`, `document_count=1`, and `comments_count=1`.

The collection's registration password has since been changed to generate at run time instead of being stored in the exported JSON. Re-run the final collection before treating the edited export as runtime-verified.

## Submission follow-up

- Record and link the required 5–10 minute demo video in the root README; the README currently has a clearly marked placeholder.
- Before publishing, verify Git status and tracked files. The current working directory is not a Git checkout, so tracked-file status has not been confirmed.
- Keep local `.env`, virtual environments, and the supplied assignment PDF out of a public commit unless its redistribution is explicitly permitted.
