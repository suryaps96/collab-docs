# CollabDocs — Collaborative Document Platform

CollabDocs is an API-only collaborative document backend built for teams that need to organize workspaces, manage access, keep document history, discuss changes, and audit document activity. The Airtribe brief is the requirements baseline; this README describes the current implementation.

## 1. Project overview

Users create workspaces and collaborate on documents through a Django REST Framework API. Workspace memberships define admin, editor, and viewer roles. Documents retain version snapshots; comments support replies; tags classify documents; and document saves produce audit records.

There is no frontend. Postman is the API client.

## 2. Features

- Public user registration and HTTP Basic / session authentication.
- Workspace creation with automatic admin membership for its owner.
- Workspace member management with admin, editor, and viewer roles.
- Workspace-scoped document listing and access checks.
- Document create, update, partial update, delete, filtering, and version history.
- Document comments and threaded replies.
- Tags and document-tag associations.
- Document audit logging through a `post_save` signal.
- Workspace and document statistics.
- Request middleware logging method, path, status, and elapsed milliseconds.

User API responses never include passwords. Email and phone are omitted when an authenticated user retrieves another user's record.

## 3. Technology stack

Versions pinned in `requirements.txt`:

- Python 3.13 (the inspected project virtual environment uses 3.13.2; Python is not pinned in `requirements.txt`).
- Django 6.1.4.
- Django REST Framework 3.18.3.
- PostgreSQL 16 (the image configured in `compose.yaml`).
- psycopg / psycopg-binary 3.3.9.
- python-dotenv 1.2.4.
- Postman Collection v2.1 for the submission requests.

## 4. Project structure

```text
Collab-docs/
├── accounts/                 # Custom user model, serializer and API
├── comments/                 # Comment model, replies and API
├── config/                   # Django settings and root URL configuration
├── core/                     # Request logging middleware and validators
├── documents/                # Documents, versions, audit logs and signal
├── project_docs/             # Assignment tracker and engineering notes
├── tags/                     # Tags and document associations
├── workspaces/               # Workspaces, memberships and permissions
├── .env.example              # Safe local environment template
├── CollabDocs.postman_collection.json
├── compose.yaml              # PostgreSQL service
├── manage.py
└── requirements.txt
```

## 5. Prerequisites

- Python 3.13 (the inspected virtual environment uses Python 3.13.2).
- Podman with a Compose provider, or Docker Compose v2.
- Postman to import and execute the collection.

The application runs on the host; Compose starts only PostgreSQL. The database is exposed on host port `15434` and container port `5432`.

## 6. Environment configuration

Copy the safe template and replace the placeholder values locally:

```bash
cp .env.example .env
```

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Django cryptographic signing key. Use a private random value; do not commit it. |
| `DEBUG` | Enables Django debug mode only when the value is exactly `True`; use `False` outside local development. |
| `DB_NAME` | PostgreSQL database name; also used by Compose as `POSTGRES_DB`. |
| `DB_USER` | PostgreSQL user; also used by Compose as `POSTGRES_USER`. |
| `DB_PASSWORD` | PostgreSQL password; also used by Compose as `POSTGRES_PASSWORD`. |
| `DB_HOST` | Database hostname from the Django process. Use `localhost` when Django runs on the host. |
| `DB_PORT` | Database host port. The supplied Compose file maps `15434` to PostgreSQL's `5432`. |

`config/settings.py` loads `.env` using `python-dotenv`. Compose reads `.env` for its `DB_*` substitutions. The `.gitignore` excludes `.env` and other local `.env.*` files while allowing `.env.example`; ignore rules do not untrack a file already added to Git, so verify tracked files before publishing.

## 7. Installation and setup

Replace `<repository-url>` with the repository's actual clone URL:

```bash
git clone <repository-url>
cd Collab-docs
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` with local-only secret values, then start PostgreSQL with your chosen Compose provider:

```bash
# Docker Compose v2
docker compose up -d db

# Or Podman with a Compose provider
podman compose up -d db
```

Wait for PostgreSQL to accept connections before migrating:

```bash
docker compose exec db sh -c 'until pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"; do sleep 1; done'
```

With Podman, use `podman compose exec` instead of `docker compose exec`.

Apply migrations, check the project, and start Django:

```bash
python manage.py migrate
python manage.py check
python manage.py runserver 127.0.0.1:8000
```

Use the local API base URL `http://127.0.0.1:8000`. These migration instructions are for the intended local development database. Do not apply migrations to a production database without a separately reviewed deployment plan and backup.

## 8. Database and migrations

Django uses PostgreSQL configured through `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT`. `compose.yaml` starts PostgreSQL 16 and stores its data in the persistent `collabdocs_pgdata` volume.

Run `python manage.py migrate` to apply the checked-in migrations to the configured local database. No migration or database operation is performed by importing the Postman collection.

The Django admin URL is configured at `/admin/`. The custom user model has additional required fields (`phone`, `first_name`, and `last_name`); the default `createsuperuser` workflow for these fields has not been verified. Use the registration API for normal API accounts. Verify a superuser workflow separately before relying on it.

## 9. API documentation

All routes below are under `http://127.0.0.1:8000`. User registration is unauthenticated; other API routes require authentication unless stated otherwise. Successful status codes below reflect the current DRF viewsets.

All application resource IDs—users, workspaces, memberships, documents, document versions, comments, tags, and audit logs—are UUIDs. Use identifiers returned by API responses; IDs are not sequential integers.

The tables below list the **17 assignment-required endpoint entries**. Additional implemented routes are listed separately after the required endpoints.

### Users

| Method | Route | Purpose / body / query | Auth | Success |
|---|---|---|---|---:|
| `POST` | `/api/users/` | Register. JSON: `username`, `email`, `phone`, `first_name`, `last_name`, `password`. | No | 201 |
| `GET` | `/api/users/{id}/` | Retrieve a user by UUID. | Yes | 200 |

### Workspaces

| Method | Route | Purpose / body / query | Auth | Success |
|---|---|---|---|---:|
| `POST` | `/api/workspaces/` | Create a workspace. JSON: `{"name":"Design Team"}`. Owner is the authenticated user; `owner` is read-only. | Yes | 201 |
| `GET` | `/api/workspaces/{id}/` | Retrieve a member-visible workspace and member count. | Workspace member | 200 |
| `POST` | `/api/workspaces/{id}/members/` | Add a member. JSON: `{"user":"<user-uuid>","role":"editor"}`; role is `admin`, `editor`, or `viewer`. Duplicate membership returns 409. | Workspace admin | 201 |
| `GET` | `/api/workspaces/{id}/members/` | List workspace members and roles. | Workspace member | 200 |
| `GET` | `/api/workspaces/{id}/summary/` | Return `member_count`, `document_count`, and `comments_count`. | Workspace member | 200 |

### Documents

| Method | Route | Purpose / body / query | Auth | Success |
|---|---|---|---|---:|
| `POST` | `/api/documents/` | Create a document. JSON: `title`, `content`, `workspace`, and optional `status` (`draft`, `published`, `archived`). `created_by` is assigned by the server. | Workspace admin/editor | 201 |
| `PUT` | `/api/documents/{id}/` | Replace editable document fields. JSON: `title`, `content`, `workspace`, `status`. Saves a new version. | Workspace admin/editor | 200 |
| `GET` | `/api/documents/` | List documents visible to the caller. Query parameters: `workspace`, `status`, `tag`, `search`; search matches title or content. | Authenticated; results scoped to memberships | 200 |
| `GET` | `/api/documents/{id}/versions/` | List version snapshots, newest version first. | Workspace member | 200 |
| `GET` | `/api/documents/{id}/stats/` | Return `version_count`, `contributor_count`, and `comment_count`. | Workspace member | 200 |
| `POST` | `/api/documents/{id}/tags/` | Attach tags. JSON: `{"tag_ids":["<tag-uuid>"]}`; the list must be non-empty and all tags must exist. | Workspace admin/editor | 200 |

Document create/update plus version creation are wrapped in atomic transactions.

### Comments

| Method | Route | Purpose / body / query | Auth | Success |
|---|---|---|---|---:|
| `POST` | `/api/comments/` | Create a top-level comment or reply. JSON: `document`, `content`, and optional `parent`. The server sets `author`; a parent must belong to the same document. | Workspace admin/editor | 201 |
| `GET` | `/api/comments/?document={id}` | List comments visible in the caller's workspaces; `document` is the assignment's canonical filter. Other supported filters: `parent`, `author`, `search`. The API also accepts `document_id` as an alias. | Authenticated; results scoped to memberships | 200 |

On comment updates, `document` is read-only.

### Tags

| Method | Route | Purpose / body / query | Auth | Success |
|---|---|---|---|---:|
| `POST` | `/api/tags/` | Create a tag. JSON: `{"name":"planning"}`. Tag names are unique. | Authenticated | 201 |

Tag list filtering accepts `document` and `name`. The serialized `documents` field is read-only and includes only documents visible to the caller. Tag CRUD is authenticated; the viewset does not define separate admin/editor/viewer permissions. List and detail querysets only expose tags attached to documents in the caller's workspaces.

### Audit logs

| Method | Route | Purpose / body / query | Auth | Success |
|---|---|---|---|---:|
| `GET` | `/api/audit-logs/?actor={id}&from={datetime}&to={datetime}` | List document audit entries. Filters are optional; datetimes should be ISO 8601. Reversed ranges and invalid filter values return 400. | Authenticated workspace admin; results scoped to documents in admin workspaces | 200 |

Audit logs are read-only through this API.

### Additional implemented routes (not part of the 17 required endpoints)

These are standard `ModelViewSet` actions or additional custom actions beyond the required endpoint list:

- Users: `GET /api/users/`.
- Workspaces: `GET /api/workspaces/`; `PUT`, `PATCH`, and `DELETE /api/workspaces/{id}/`.
- Documents: `GET /api/documents/{id}/`; `PATCH` and `DELETE /api/documents/{id}/`.
- Comments: `GET /api/comments/{id}/`; `PUT`, `PATCH`, and `DELETE /api/comments/{id}/`; `GET /api/comments/{id}/replies/`.
- Tags: `GET /api/tags/`; `GET /api/tags/{id}/`; `PUT`, `PATCH`, and `DELETE /api/tags/{id}/`.
- Audit logs: `GET /api/audit-logs/{id}/`.

These additional routes remain subject to the authentication, membership, and role permissions described below.

## 10. Authentication

`REST_FRAMEWORK` configures HTTP Basic Authentication first and Session Authentication second. There is no token or login API endpoint. Use Basic Auth in Postman with a registered account's username and password. The API registration endpoint does not require credentials; later requests inherit collection-level Basic Auth.

The Postman collection uses `owner_username` and `owner_password` for collection-level Basic Auth. Registration is explicitly unauthenticated. The collection registers an owner first and a separate member second; the owner remains the authenticated account for admin operations. A unique registration password is generated by the request script at run time, rather than stored in the exported collection.

## 11. Roles and permissions

- **Admin:** Creates and manages workspaces, adds members, reads workspace data, creates/updates/deletes documents, attaches document tags, and creates/updates/deletes comments.
- **Editor:** Can create/update documents, attach tags, and create/update/delete comments in member workspaces. Cannot administer workspace membership or delete documents.
- **Viewer:** Can read member-visible workspace/document/comment data. Cannot create or edit documents or write comments.
- **Non-member:** Cannot retrieve a workspace or document outside their memberships; list endpoints are scoped to the caller's memberships.

Tag endpoints use `IsAuthenticated` rather than the workspace role permissions above. Audit-log results are scoped to documents in workspaces where the caller has the admin role.

## 12. Document versioning and audit logging

Document create and update operations save a `DocumentVersion` in the same atomic operation. Version numbers are allocated after locking the document row. The version records the document content and the saving user.

The document `post_save` signal creates an `AuditLog` entry with `created` or `updated`, the document UUID, and the actor. During document updates, the view supplies the acting user to the signal; on create, `created_by` is used.

## 13. Middleware

`RequestLoggingMiddleware` prints the HTTP method, request path, response status, and elapsed duration in milliseconds to process stdout. These are not stored in a persistent request-log system; a deployment must collect stdout if it needs retained logs.

## 14. Running tests

Run the Django test suite with:

```bash
python manage.py test
```

Django's normal test runner uses an isolated test database (named from the configured database name, typically with a `test_` prefix) rather than the configured development database for test records. It creates and tears down that test database; ensure the database user has the required test-database privileges.

## 15. Postman collection

Import [`CollabDocs.postman_collection.json`](./CollabDocs.postman_collection.json) into Postman. It contains the 17 assignment-required request entries in six folders. Set `base_url` if the server is not at `http://127.0.0.1:8000`.

In Collection Runner, the registration request chains to itself once: the first successful response is captured as `owner_user_id` and the second as `member_user_id`. Thus the collection has 17 request entries for 17 required endpoints, but a full run sends 18 HTTP requests because registration runs twice. The collection-level Basic Auth remains the owner's credentials so workspace-admin operations use the owner. Clear saved owner/member/resource variables before a fresh run. Run Tag creation and Document tag attachment before the filtered Document list request.

Importing or validating the collection does not execute API requests.

The project owner reports a successful Runner execution with 17/17 entries passing and zero failures/errors. The transaction rollback test, created/updated audit signal, middleware logs for successful and unsuccessful requests, and workspace summary counts have also been reported verified. The registration password is now generated by the collection script; rerun the final exported collection before treating the updated file as runtime-verified.

## 16. Submission demo video

Demo video link: _Add the Loom or Google Drive link before submission._

## 17. Limitations and implementation notes

- API list endpoints do not configure pagination.
- The project has no token-authentication or dedicated login endpoint; Postman uses HTTP Basic Authentication.
- The assignment tracker specifies `AuditLog.object_id` as `CharField(100)`, while the current model uses a UUID field.
- The assignment tracker requests using `instance._state.adding` in the document signal. The current signal uses Django's `post_save` `created` argument, which distinguishes creation from update.
- The original PDF's canonical Comment filter is `document`; the API also accepts `document_id` as an alias and prioritizes `document_id` if both are supplied.
- The Postman and deeper-behavior results above are reported verification; importing or statically validating the collection alone is not endpoint execution.
