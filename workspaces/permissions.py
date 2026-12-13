
from rest_framework.permissions import BasePermission
from .models import WorkspaceMember,Workspace
from documents.models import Document
from rest_framework.exceptions import NotFound,ValidationError
import uuid
from comments.models import Comment


def validate_uuid(value):
    try:
        valid_uuid = uuid.UUID(str(value))
        return valid_uuid
    except (ValueError, TypeError, AttributeError):
        raise NotFound(detail="Invalid UUID format.")

class IsWorkspaceAdmin(BasePermission):
    """
    Custom permission to only allow workspace admins to perform certain actions.
    """

    def has_permission(self, request, view):
        # Check if the user is authenticated
        if not request.user.is_authenticated:
            return False

        model = view.get_queryset().model
        object_id = validate_uuid(view.kwargs.get('pk'))

        if model == Workspace:
            workspace_id = object_id
            if not Workspace.objects.filter(id=workspace_id).exists():
                raise NotFound(detail="Workspace not found.")
        elif model == Document:
            try:
                document = Document.objects.get(id=object_id)
            except Document.DoesNotExist:
                raise NotFound(detail="Document not found.")
            workspace_id = document.workspace_id  # Assuming the document object has a workspace_id attribute
        else:
            return False

        # Check if the user is an admin of the workspace
        return request.user.workspace_memberships.filter(workspace_id=workspace_id, role='admin').exists()

class IsWorkspaceMember(BasePermission):
    """
    Custom permission to only allow workspace members to perform certain actions.
    """

    def has_permission(self, request, view):
        # Check if the user is authenticated
        if not request.user.is_authenticated:
            return False
        model = view.get_queryset().model
        object_id = validate_uuid(view.kwargs.get('pk'))
        if model == Workspace:
            # Get the workspace ID from the URL kwargs
            workspace_id = object_id
            if not Workspace.objects.filter(id=workspace_id).exists():
                raise NotFound(detail="Workspace not found.")
        elif model == Document:
            try:
                document = Document.objects.get(id=object_id)
            except Document.DoesNotExist:
                raise NotFound(detail="Document not found.")
            workspace_id = document.workspace_id  # Assuming the document object has a workspace_id attribute
        else:
            return False


        # Check if the user is a member of the workspace
        return request.user.workspace_memberships.filter(workspace_id=workspace_id).exists()

class CanEditDocument(BasePermission):
    """
    Custom permission to only allow workspace members with 'admin' or 'editor' roles to edit documents.
    """

    def has_permission(self, request, view):
        # Check if the user is authenticated
        if not request.user.is_authenticated:
            return False

        # Get the workspace ID from the document
        document_id = validate_uuid(view.kwargs.get('pk'))
        try:
            document = Document.objects.get(id=document_id)
        except Document.DoesNotExist:
            raise NotFound(detail="Document not found.")
        workspace_id = document.workspace_id  # Assuming the document object has a workspace_id attribute

        # Check if the user is an admin or editor of the workspace
        return request.user.workspace_memberships.filter(workspace_id=workspace_id, role__in=['admin', 'editor']).exists()

class CanCreateDocument(BasePermission):
    """
    Custom permission to only allow workspace members with 'admin' or 'editor' roles to create documents.
    """

    def has_permission(self, request, view):
        # Check if the user is authenticated
        if not request.user.is_authenticated:
            return False

        # Get the workspace ID from the request data
        workspace_id = request.data.get('workspace')
        if not workspace_id:
            raise ValidationError(detail="Workspace ID is required to create a document.")
        try:
            validated_workspace_id = validate_uuid(workspace_id)
        except NotFound:
            raise ValidationError(detail="Invalid workspace ID format.")

        if not Workspace.objects.filter(id=validated_workspace_id).exists():
            raise NotFound(detail="Workspace not found.")

        # Check if the user is an admin or editor of the workspace
        return request.user.workspace_memberships.filter(workspace_id=validated_workspace_id, role__in=['admin', 'editor']).exists()

class CanAccessComment(BasePermission):
    """
    Custom permission to only allow workspace members to access comments.
    """

    def has_permission(self, request, view):
        # Check if the user is authenticated
        if not request.user.is_authenticated:
            return False

        # Get the comment ID from the URL kwargs
        if view.action == 'create':
            document_id = request.data.get('document')
            if not document_id:
                raise ValidationError(detail="Document ID is required to create a comment.")

            try:
                validated_document_id = validate_uuid(document_id)
            except NotFound:
                raise ValidationError(detail="Invalid document ID format.")
            try:
                document = Document.objects.get(id=validated_document_id)
            except Document.DoesNotExist:
                raise NotFound(detail="Document not found.")
            workspace_id = document.workspace_id  # Assuming the document object has a workspace_id attribute
            return request.user.workspace_memberships.filter(workspace_id=workspace_id, role__in=['admin', 'editor']).exists()
        comment_id = validate_uuid(view.kwargs.get('pk'))
        try:
            comment = Comment.objects.get(id=comment_id)
        except Comment.DoesNotExist:
            raise NotFound(detail="Comment not found.")

        document = comment.document
        workspace_id = document.workspace_id  # Assuming the document object has a workspace_id attribute

        if request.method in    ['GET', 'HEAD', 'OPTIONS']:
            # Allow read-only access for workspace members
            return request.user.workspace_memberships.filter(workspace_id=workspace_id).exists()
        if request.method in ['POST', 'PUT', 'PATCH', 'DELETE']:
            # Allow write access only for workspace members with 'admin' or 'editor' roles
            return request.user.workspace_memberships.filter(workspace_id=workspace_id, role__in=['admin', 'editor']).exists()
        return False
