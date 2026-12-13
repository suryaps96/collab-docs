# CollabDocs — Architecture & Engineering Decisions

> This document records implementation choices. The Airtribe brief remains authoritative where it specifies behaviour.
>
> Historical note: sections labelled “proposal” and “open decisions” are planning notes from before implementation, not a description of current code. See the root README and source for the as-built behavior.

## 1. System scope

CollabDocs is an API-only collaborative document backend. Postman is the client; a frontend is explicitly out of scope.

## 2. Required technology baseline

- Python
- Django
- Django REST Framework
- PostgreSQL
- Environment variables loaded from `.env`
- Postman for API verification

Exact package versions and supporting libraries: **to be selected and pinned during setup**.

## 3. Required domain models

The brief mandates: `User`, `Workspace`, `WorkspaceMember`, `Document`, `DocumentVersion`, `Comment`, `Tag`, `AuditLog`.

All models use UUID primary keys. See `REQUIREMENTS.md` for field-level specifications and constraints.

## 4. Proposed app layout

Initial proposal, subject to validation before implementation:

```text
Collab-docs/
├── config/                 # Django project configuration
├── accounts/               # User model and user APIs
├── workspaces/             # Workspace and membership APIs
├── documents/              # Documents, versions and tags
├── comments/               # Comments and threaded replies
├── audit/                  # AuditLog model and audit endpoints
├── project_docs/           # Project handover documentation
├── manage.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

We will decide whether to use a custom user model before the first migration. This is an important early decision because changing user-model configuration after migrations can be disruptive.

## 5. Non-negotiable integrity flows

### Workspace creation
Create the Workspace and its owner’s WorkspaceMember row with role `admin` inside one `transaction.atomic()` block. A failure should roll back the whole operation.

### Document create/update
Save the document and create its corresponding DocumentVersion in the same atomic transaction. The brief requires a version on every save.

### Document audit signal
A `post_save` signal on Document writes an AuditLog row. Use `instance._state.adding` to distinguish creation from update. The signal must be registered through `AppConfig.ready()`.

### Duplicate workspace membership
The database unique constraint is the final integrity guard. Catch `IntegrityError` and return HTTP 409 for duplicate membership creation.

## 6. API design baseline

- Use `ModelViewSet` for standard CRUD.
- Use `@action` for custom resource actions such as workspace summary, document versions, document stats and document tags.
- Use meaningful validation errors and appropriate HTTP response codes.
- Apply `select_related` for nested related-object data and the filtering/aggregation techniques listed in the requirements.

## 7. Decisions log

Record each decision with date, context, decision and consequence.

| Date | Decision | Reason / consequence | Type |
|---|---|---|---|
| 2026-12-08 | Airtribe brief is the requirements baseline | Prevents accidental scope changes | Project rule |
| 2026-12-08 | Keep a local Markdown handover set | Supports continuity across long chats | Workflow decision |
| 2026-12-12 | Comment list uses `document` as canonical | Matches the brief; `document_id` remains an API alias | API |
| 2026-12-12 | Basic auth is listed before session auth | Unauthenticated calls return 401. Existing resources a member cannot access stay 403. Missing ids stay 404 | API |
| 2026-12-12 | Signal keeps the `created` argument | `post_save` runs after Django sets `_state.adding` to false | Signal |
| 2026-12-12 | No pagination | The brief does not require it | API |

## 8. Open decisions

- [ ] Custom user model strategy and authentication approach.
- [ ] Django project and app naming.
- [ ] Permission matrix: what admin, editor and viewer can do, beyond the role names specified in the brief.
- [ ] Whether to add pagination and default ordering.
- [ ] Exact API response shape and error format.
- [ ] How to test rollback behaviour reliably for the demo.

Do not treat an open decision as settled. Discuss and record it before implementation.
