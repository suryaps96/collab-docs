# CollabDocs — Project Changelog

Record meaningful project changes. Keep entries concise and link them to milestones or decisions where possible.

## 2026-12-12
- The comment list uses the assignment's canonical `document` query parameter; the API also accepts `document_id` as an alias.
- Basic authentication is registered before session authentication so unauthenticated API calls return HTTP 401.
- Document version numbers are allocated with `select_for_update` inside the existing atomic save.
- Tag list prefetches the caller's visible documents so `get_documents` does not query once per tag.
- Added `documents/tests.py`. It runs on Django's isolated test database.

## 2026-12-08
- Created the project documentation baseline.
- Recorded the Airtribe brief requirements, required models, 17 endpoints, technical constraints, marking rubric and submission deliverables.
- No application code or Django project created yet.
