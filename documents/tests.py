import uuid
from unittest.mock import patch

from django.db import IntegrityError
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.db import connection
from rest_framework.test import APIClient

from accounts.models import User
from comments.models import Comment
from documents.models import AuditLog, Document, DocumentVersion
from tags.models import Tag
from workspaces.models import Workspace, WorkspaceMember


def user(suffix):
    return User.objects.create_user(
        username=f"t_{suffix}_{uuid.uuid4().hex[:6]}",
        email=f"{suffix}_{uuid.uuid4().hex[:8]}@example.test",
        password="TestPass123!",
        phone=f"9{uuid.uuid4().int % 10**10:010d}"[:15],
        first_name="T",
        last_name=suffix[:40],
    )


class CollabDocsRegressionTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = user("admin")
        self.editor = user("editor")
        self.viewer = user("viewer")
        self.outsider = user("outsider")

    def auth(self, person):
        self.client.force_authenticate(person)

    def make_workspace(self, owner):
        self.auth(owner)
        response = self.client.post("/api/workspaces/", {"name": "WS", "owner": str(self.outsider.id)}, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(str(response.data["owner"]), str(owner.id))
        return response.data["id"]

    def test_unauthenticated_user_list_is_401_and_registration_works(self):
        self.client.force_authenticate(None)
        denied = self.client.get("/api/users/")
        self.assertEqual(denied.status_code, 401)
        self.assertNotIn("email", denied.content.decode())
        created = self.client.post("/api/users/", {
            "username": f"new_{uuid.uuid4().hex[:6]}",
            "email": f"new_{uuid.uuid4().hex[:6]}@example.test",
            "password": "TestPass123!",
            "phone": f"8{uuid.uuid4().int % 10**10:010d}"[:15],
            "first_name": "N",
            "last_name": "U",
        }, format="json")
        self.assertEqual(created.status_code, 201)
        self.assertNotIn("password", created.data)
        self.assertTrue(User.objects.get(id=created.data["id"]).check_password("TestPass123!"))

    def test_other_users_email_and_phone_hidden(self):
        self.auth(self.editor)
        response = self.client.get(f"/api/users/{self.admin.id}/")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("email", response.data)
        self.assertNotIn("phone", response.data)
        self.assertNotIn("password", response.data)

    def test_workspace_isolation_and_duplicate_member(self):
        ws = self.make_workspace(self.admin)
        self.auth(self.admin)
        self.assertEqual(self.client.post(f"/api/workspaces/{ws}/members/", {"user": str(self.editor.id), "role": "editor"}, format="json").status_code, 201)
        self.assertEqual(self.client.post(f"/api/workspaces/{ws}/members/", {"user": str(self.viewer.id), "role": "viewer"}, format="json").status_code, 201)
        dup = self.client.post(f"/api/workspaces/{ws}/members/", {"user": str(self.editor.id), "role": "viewer"}, format="json")
        self.assertEqual(dup.status_code, 409)
        bad = self.client.post(f"/api/workspaces/{ws}/members/", {"user": str(self.outsider.id), "role": "boss"}, format="json")
        self.assertEqual(bad.status_code, 400)
        self.auth(self.editor)
        self.assertEqual(self.client.post(f"/api/workspaces/{ws}/members/", {"user": str(self.outsider.id), "role": "viewer"}, format="json").status_code, 403)
        self.auth(self.outsider)
        detail = self.client.get(f"/api/workspaces/{ws}/")
        self.assertEqual(detail.status_code, 403)
        self.assertNotIn(ws, detail.content.decode())
        missing = self.client.get("/api/workspaces/11111111-1111-1111-1111-111111111111/")
        self.client.force_authenticate(self.admin)
        missing = self.client.get("/api/workspaces/11111111-1111-1111-1111-111111111111/")
        self.assertEqual(missing.status_code, 404)

    def test_document_versions_permissions_and_filters(self):
        ws = self.make_workspace(self.admin)
        self.auth(self.admin)
        self.client.post(f"/api/workspaces/{ws}/members/", {"user": str(self.editor.id), "role": "editor"}, format="json")
        self.client.post(f"/api/workspaces/{ws}/members/", {"user": str(self.viewer.id), "role": "viewer"}, format="json")
        self.auth(self.viewer)
        self.assertEqual(self.client.post("/api/documents/", {"title": "no", "content": "x", "workspace": ws, "status": "draft"}, format="json").status_code, 403)
        self.auth(self.editor)
        created = self.client.post("/api/documents/", {"title": "Beta", "content": "searchme", "workspace": ws, "status": "published", "created_by": str(self.outsider.id)}, format="json")
        self.assertEqual(created.status_code, 201)
        self.assertEqual(str(created.data["created_by"]), str(self.editor.id))
        self.assertEqual(created.data["version_count"], 1)
        doc = created.data["id"]
        patched = self.client.patch(f"/api/documents/{doc}/", {"content": "edited"}, format="json")
        self.assertEqual(patched.status_code, 200)
        self.assertEqual(patched.data["version_count"], 2)
        self.assertEqual(DocumentVersion.objects.filter(document_id=doc).count(), 2)
        self.auth(self.outsider)
        hidden = self.client.get(f"/api/documents/{doc}/")
        self.assertEqual(hidden.status_code, 403)
        self.assertNotIn("searchme", hidden.content.decode())
        self.auth(self.admin)
        listed = self.client.get(f"/api/documents/?workspace={ws}&status=published&search=Beta")
        self.assertEqual(listed.status_code, 200)
        self.assertTrue(any(row["id"] == doc for row in listed.data))
        self.assertEqual(self.client.get("/api/documents/?workspace=not-a-uuid").status_code, 400)
        self.assertEqual(self.client.get("/api/documents/?status=nope").status_code, 400)
        self.auth(self.editor)
        self.assertEqual(self.client.delete(f"/api/documents/{doc}/").status_code, 403)
        self.auth(self.admin)
        self.assertEqual(self.client.delete(f"/api/documents/{doc}/").status_code, 204)

    def test_comment_document_id_contract(self):
        ws = self.make_workspace(self.admin)
        self.auth(self.admin)
        self.client.post(f"/api/workspaces/{ws}/members/", {"user": str(self.editor.id), "role": "editor"}, format="json")
        self.client.post(f"/api/workspaces/{ws}/members/", {"user": str(self.viewer.id), "role": "viewer"}, format="json")
        doc = self.client.post("/api/documents/", {"title": "D", "content": "c", "workspace": ws, "status": "draft"}, format="json").data["id"]
        other = self.make_workspace(self.outsider)
        self.auth(self.outsider)
        other_doc = self.client.post("/api/documents/", {"title": "O", "content": "c", "workspace": other, "status": "draft"}, format="json").data["id"]
        self.auth(self.editor)
        comment = self.client.post("/api/comments/", {"document": doc, "content": "hello"}, format="json")
        self.assertEqual(comment.status_code, 201)
        self.assertEqual(str(comment.data["author"]), str(self.editor.id))
        empty_doc = self.client.post("/api/documents/", {"title": "Empty", "content": "c", "workspace": ws, "status": "draft"}, format="json").data["id"]
        self.auth(self.viewer)
        listed = self.client.get(f"/api/comments/?document_id={doc}")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual([row["id"] for row in listed.data], [comment.data["id"]])
        none = self.client.get(f"/api/comments/?document_id={empty_doc}")
        self.assertEqual(none.status_code, 200)
        self.assertEqual(none.data, [])
        missing = self.client.get("/api/comments/")
        self.assertEqual(missing.status_code, 200)
        self.assertTrue(any(row["id"] == comment.data["id"] for row in missing.data))
        self.assertEqual(self.client.get("/api/comments/?document_id=not-a-uuid").status_code, 400)
        self.auth(self.outsider)
        foreign = self.client.get(f"/api/comments/?document_id={doc}")
        self.assertEqual(foreign.status_code, 200)
        self.assertEqual(foreign.data, [])
        self.auth(self.editor)
        moved = self.client.patch(f"/api/comments/{comment.data['id']}/", {"document": other_doc, "content": "stays"}, format="json")
        self.assertEqual(Comment.objects.get(id=comment.data["id"]).document_id, uuid.UUID(doc))
        self.assertIn(moved.status_code, (200, 400))
        self.auth(self.viewer)
        self.assertEqual(self.client.post("/api/comments/", {"document": doc, "content": "no"}, format="json").status_code, 403)

    def test_workspace_and_document_rollbacks(self):
        self.auth(self.admin)
        with patch("workspaces.views.WorkspaceMember.objects.create", side_effect=IntegrityError("forced")):
            with self.assertRaises(IntegrityError):
                self.client.post("/api/workspaces/", {"name": "rollback-ws"}, format="json")
        self.assertFalse(Workspace.objects.filter(name="rollback-ws").exists())

        ws = self.make_workspace(self.admin)
        with patch("documents.views.DocumentVersion.objects.create", side_effect=IntegrityError("forced")):
            with self.assertRaises(IntegrityError):
                self.client.post("/api/documents/", {"title": "rollback-doc", "content": "z", "workspace": ws, "status": "draft"}, format="json")
        self.assertFalse(Document.objects.filter(title="rollback-doc").exists())

        self.auth(self.admin)
        doc = self.client.post("/api/documents/", {"title": "keep", "content": "original", "workspace": ws, "status": "draft"}, format="json").data["id"]
        with patch("documents.views.DocumentVersion.objects.create", side_effect=IntegrityError("forced")):
            with self.assertRaises(IntegrityError):
                self.client.patch(f"/api/documents/{doc}/", {"content": "changed"}, format="json")
        self.assertEqual(Document.objects.get(id=doc).content, "original")
        self.assertEqual(DocumentVersion.objects.filter(document_id=doc).count(), 1)

    def test_audit_and_signal(self):
        ws = self.make_workspace(self.admin)
        self.auth(self.admin)
        doc = self.client.post("/api/documents/", {"title": "A", "content": "c", "workspace": ws, "status": "draft"}, format="json").data["id"]
        self.client.patch(f"/api/documents/{doc}/", {"content": "c2"}, format="json")
        created = AuditLog.objects.get(object_id=doc, action="created")
        self.assertEqual(created.actor_id, self.admin.id)
        self.assertEqual(created.model_name, "Document")
        self.assertTrue(AuditLog.objects.filter(object_id=doc, action="updated", actor=self.admin).exists())
        logs = self.client.get(f"/api/audit-logs/?actor={self.admin.id}")
        self.assertEqual(logs.status_code, 200)
        self.assertTrue(any(row["object_id"] == doc for row in logs.data))
        self.assertEqual(self.client.get("/api/audit-logs/?from=2030-01-02T00:00:00Z&to=2030-01-01T00:00:00Z").status_code, 400)
        self.client.post(f"/api/workspaces/{ws}/members/", {"user": str(self.editor.id), "role": "editor"}, format="json")
        self.auth(self.editor)
        self.assertEqual(self.client.get("/api/audit-logs/").data, [])

    def test_tag_query_count_stays_flat(self):
        ws = self.make_workspace(self.admin)
        self.auth(self.admin)
        doc = self.client.post("/api/documents/", {"title": "D", "content": "c", "workspace": ws, "status": "draft"}, format="json").data["id"]
        for i in range(5):
            tag = Tag.objects.create(name=f"small-{i}-{uuid.uuid4().hex[:4]}")
            tag.documents.add(doc)
        with CaptureQueriesContext(connection) as small:
            self.client.get("/api/tags/")
        for i in range(45):
            tag = Tag.objects.create(name=f"large-{i}-{uuid.uuid4().hex[:4]}")
            tag.documents.add(doc)
        with CaptureQueriesContext(connection) as large:
            self.client.get("/api/tags/")
        self.assertLessEqual(len(large.captured_queries), len(small.captured_queries) + 2)

    def test_middleware_records_status(self):
        from django.http import HttpResponse
        from core.middleware import RequestLoggingMiddleware
        import io
        from contextlib import redirect_stdout
        request = self.client.request().wsgi_request if False else None
        from django.test import RequestFactory
        raw = RequestFactory().get("/api/probe/")
        buf = io.StringIO()
        with redirect_stdout(buf):
            response = RequestLoggingMiddleware(lambda r: HttpResponse(status=404))(raw)
        self.assertEqual(response.status_code, 404)
        text = buf.getvalue()
        self.assertIn("GET", text)
        self.assertIn("/api/probe/", text)
        self.assertIn("404", text)
        self.assertIn("ms", text)
