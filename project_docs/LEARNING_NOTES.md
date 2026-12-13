# CollabDocs — Learning Notes

> Capture concepts as they are taught and applied. Prefer explanations in your own words, examples from this project and questions to revisit.

## How to use this file

For each concept, record:
1. What it means.
2. Why this project needs it.
3. Where we implemented it (file/class/function).
4. A short example or explanation in your own words.
5. What is still unclear.

## 2026-12-12

`GET /api/comments/?document=` is the assignment's canonical filter. The API also accepts `document_id` as an alias (and prioritizes it if both are supplied). An empty value is not required; without it the list is still limited to the caller's workspaces. A bad UUID is HTTP 400.

Unauthenticated requests are HTTP 401 because `BasicAuthentication` is first and supplies `WWW-Authenticate`. An authenticated user who is not a member of an existing workspace or document gets HTTP 403. That confirms the resource exists. A well-formed id that does not exist is HTTP 404.

`post_save` receives `created`. Checking `instance._state.adding` there would mark every save as an update.

## Topics to cover

### Python
- [ ] Imports, modules and packages
- [ ] Classes and object-oriented programming
- [ ] Exceptions and error handling
- [ ] Virtual environments and dependency pinning

### Django
- [ ] Project vs app
- [ ] Models and fields
- [ ] ForeignKey and ManyToManyField
- [ ] Migrations
- [ ] Signals and AppConfig

### Django REST Framework
- [ ] Serializers and validation
- [ ] ModelViewSet and routers
- [ ] `@action`
- [ ] Permissions and authentication
- [ ] HTTP status codes and API errors

### Database and query optimisation
- [ ] UUID primary keys
- [ ] UniqueConstraint
- [ ] `select_related` and `prefetch_related`
- [ ] `filter()` lookups and `Q` objects
- [ ] `annotate()`, `aggregate()` and `Count`
- [ ] `values_list()`

### Integrity and operations
- [ ] `transaction.atomic()`
- [ ] `IntegrityError` and rollback
- [ ] Middleware request lifecycle
- [ ] Postman collections and environment variables
- [ ] PostgreSQL configuration using `.env`

## Session notes

_Add dated notes below as we progress._
