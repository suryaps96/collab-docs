# CollabDocs — Requirements Tracker

> **Authority:** Airtribe assignment brief, “CollabDocs - Collaborative Document Platform”, 7 pages.
> Mandatory requirements must not be removed or silently changed. Page references below refer to the supplied PDF.

## 1. Project overview (PDF page 1)

Build an API-only backend for a platform where users can:
- Create workspaces.
- Invite collaborators.
- Write and version documents.
- Leave comments.
- Control access with role-based permissions.

Required technologies/concepts named in the brief:
- Django and Django REST Framework.
- PostgreSQL.
- ModelViewSets, serializers, filtering, aggregations, transactions, middleware and signals.
- Postman as the API client; frontend is out of scope.

## 2. Required data models (PDF pages 1–3)

All eight models are mandatory. Every primary key must be a UUIDField using `uuid.uuid4` and `editable=False`. Additional fields may be added.

| Model | Required fields / behaviour |
|---|---|
| User | `id` UUID PK; `first_name` CharField(50); `last_name` CharField(50); `email` CharField(254), unique; `phone` CharField(15), unique; `created_at` DateTimeField(auto_now_add=True) |
| Workspace | `id` UUID PK; `name` CharField(255); `owner` FK to User, `on_delete=CASCADE`; `is_active` BooleanField(default=True); `created_at` DateTimeField(auto_now_add=True) |
| WorkspaceMember | `id` UUID PK; `workspace` FK to Workspace, CASCADE; `user` FK to User, CASCADE; `role` CharField with TextChoices: admin, editor, viewer; `joined_at` auto_now_add; unique constraint on `(workspace, user)` |
| Document | `id` UUID PK; `title` CharField(255); `content` TextField; `workspace` FK to Workspace, CASCADE; `created_by` FK to User, SET_NULL, null=True; `status` TextChoices: draft, published, archived; `updated_at` auto_now=True |
| DocumentVersion | `id` UUID PK; `document` FK to Document, CASCADE; `content` TextField snapshot; `version_number` PositiveIntegerField; `saved_by` FK to User, SET_NULL, null=True; `saved_at` auto_now_add |
| Comment | `id` UUID PK; `document` FK to Document, CASCADE; `author` FK to User, SET_NULL, null=True; `content` TextField; `parent` self-FK, null=True, blank=True, SET_NULL, related_name=`replies`; `created_at` auto_now_add |
| Tag | `id` UUID PK; `name` CharField(100), unique; ManyToManyField to Document, related_name=`tags`, blank=True |
| AuditLog | `id` UUID PK; `actor` FK to User, SET_NULL, null=True; `action` CharField(50), e.g. created/updated; `model_name` CharField(100); `object_id` CharField(100); `timestamp` auto_now_add |

### Model constraints and special behaviour

- `WorkspaceMember`: `UniqueConstraint` on `(workspace, user)` in model `Meta`.
- Every Document save must create a `DocumentVersion` inside the same `transaction.atomic()` block.
- Compute `version_number` as `Document.versions.count() + 1` inside create/update logic before saving the version. The brief refers to `Document.versions`; ensure the FK reverse relation is configured consistently.
- Workspace creation must add its owner as a `WorkspaceMember` with role `admin` inside one `transaction.atomic()` block.
- `Workspace.is_active` defaults to `True`.
- `Document.status` and `WorkspaceMember.role` must use `TextChoices`.
- Comment `parent` is self-referential; no parent means a top-level comment.
- Tag–Document relationship is many-to-many.
- AuditLog is written automatically by a `post_save` signal on Document. Use `instance._state.adding` to distinguish create from update.

## 3. Required API endpoints (PDF page 4)

Use `ModelViewSet` for standard CRUD and `@action` for custom endpoints.

| # | Method | Endpoint | Expected behaviour |
|---:|---|---|---|
| 1 | POST | `/api/users/` | Create a user |
| 2 | GET | `/api/users/{id}/` | Get user by ID |
| 3 | POST | `/api/workspaces/` | Create workspace and auto-add owner as admin |
| 4 | GET | `/api/workspaces/{id}/` | Get workspace with member count |
| 5 | POST | `/api/workspaces/{id}/members/` | Add a member with a role |
| 6 | GET | `/api/workspaces/{id}/members/` | List all members with roles |
| 7 | GET | `/api/workspaces/{id}/summary/` | Document count, member count, total comments |
| 8 | POST | `/api/documents/` | Create document and first version atomically |
| 9 | PUT | `/api/documents/{id}/` | Update document content and save a new version |
| 10 | GET | `/api/documents/` | List/filter documents by workspace, status, tag name, search title |
| 11 | GET | `/api/documents/{id}/versions/` | List document versions in order |
| 12 | GET | `/api/documents/{id}/stats/` | Version count, comment count, contributor count |
| 13 | POST | `/api/documents/{id}/tags/` | Add one or more tags to a document |
| 14 | POST | `/api/comments/` | Add top-level comment or reply |
| 15 | GET | `/api/comments/?document={id}` | List document comments, threaded |
| 16 | POST | `/api/tags/` | Create a tag |
| 17 | GET | `/api/audit-logs/?actor={id}&from={date}&to={date}` | Filter audit logs by actor ID and date range |

The implementation also accepts `document_id` as an alias for the required `document` comment-list filter.

## 4. Middleware requirement (PDF page 5)

Implement custom request-logging middleware and register it in `settings.py` `MIDDLEWARE`. For every request, print:
- HTTP method.
- Endpoint path.
- Response status code.
- Time taken in milliseconds.

The brief describes a middleware class with `__init__(self, get_response)` and `__call__(self, request)`, recording time before and after `get_response(request)`.

## 5. Technical requirements (PDF pages 5–6)

### 5.1 Models and database
- [ ] UUID primary keys for all models.
- [ ] `TextChoices` for all enums; no raw string enum definitions.
- [ ] Unique constraint on WorkspaceMember `(workspace, user)`.
- [ ] ManyToManyField between Tag and Document.
- [ ] Self-referential ForeignKey on Comment.
- [ ] All migrations committed and apply cleanly from scratch.

### 5.2 Serializers and views
- [ ] ModelViewSet wherever CRUD is standard.
- [ ] `@action` for non-standard endpoints (stats, summary, tags, versions).
- [ ] At least two `SerializerMethodField` uses across the project.
- [ ] Custom validation in at least two serializers.
- [ ] Meaningful error messages and appropriate HTTP codes: 400, 404, 409 where appropriate.
- [ ] Do not use raw APIView where ModelViewSet is appropriate.

### 5.3 QuerySets and filtering
- [ ] `select_related` on every endpoint returning nested user, workspace or document data.
- [ ] Use `filter()` with lookups (`gte`, `lte`, `in`, `__icontains`) on list endpoints that support filtering.
- [ ] Use `Q` objects for OR filtering on document list endpoint.
- [ ] Use `aggregate()` or `annotate()` with `Count` in at least three endpoints.
- [ ] Use `values_list()` where only IDs are needed.

### 5.4 Transactions and data integrity
- [ ] Workspace creation + owner membership in one `transaction.atomic()`.
- [ ] Document save + version creation in one `transaction.atomic()`.
- [ ] AuditLog written inside the same atomic block as the action it records.
- [ ] Handle `DoesNotExist` and `IntegrityError` explicitly.
- [ ] Catch `IntegrityError` on WorkspaceMember creation and return HTTP 409 for duplicate membership.

### 5.5 Middleware and signals
- [ ] Custom request logging middleware implemented and registered.
- [ ] Document `post_save` signal in `signals.py`.
- [ ] Connect signal in `AppConfig.ready()`.
- [ ] Use `instance._state.adding` to detect create vs update.
- [ ] Signal writes AuditLog with actor (`created_by`), action (`created` or `updated`), model_name (`Document`), object_id.

### 5.6 Project setup
- [ ] PostgreSQL configured via `.env`; credentials never hardcoded.
- [ ] `requirements.txt` with all dependencies pinned.
- [ ] `README.md` includes setup, server run and migration instructions.
- [ ] Postman collection `.json` committed at repository root.
- [ ] All 17 endpoints tested and working in Postman.

## 6. Marking rubric (PDF page 6)

| Area | Marks |
|---|---:|
| Models & migrations | 20 |
| Serializers & validation | 15 |
| ViewSets & routing | 15 |
| QuerySets & filtering | 15 |
| Aggregations | 10 |
| Transactions & integrity | 10 |
| Middleware & signals | 10 |
| Code quality & setup | 5 |
| **Total** | **100** |

## 7. Submission requirements (PDF pages 6–7)

All three items are required; an incomplete submission will be marked down regardless of code quality.

### GitHub repository
- [ ] Public repository with full source code.
- [ ] `.env.example` with required environment variables; do not commit real `.env`.
- [ ] Pinned `requirements.txt`.
- [ ] All migrations committed and applying cleanly.
- [ ] README with setup, run and migration instructions.
- [ ] Postman collection JSON in repository root.

### Postman collection
- [ ] Exported JSON covering all 17 endpoints.
- [ ] Sample request bodies for all POST and PUT endpoints.
- [ ] Folders: Users, Workspaces, Documents, Comments, Tags, Audit Logs.

### Demo video (5–10 minutes)
- [ ] Screen-recorded with audio; demonstrate app via Postman.
- [ ] Show one complete atomic transaction with rollback on failure.
- [ ] Show middleware logs in console during requests.
- [ ] Show at least one aggregation endpoint (stats or summary).
- [ ] Show AuditLog written by the signal after a document update.
- [ ] Upload to Loom or Google Drive and include link in README.

## 8. Status key

- `Not started`
- `In progress`
- `Blocked`
- `Implemented`
- `Verified`

Only mark a requirement **Verified** after testing it. Update the status and evidence in this document as work progresses.
