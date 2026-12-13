from rest_framework.viewsets import ModelViewSet,ReadOnlyModelViewSet
from .serializers import DocumentSerializer, DocumentVersionSerializer, AddTagsSerializer, AuditLogSerializer
from .models import Document, DocumentVersion,AuditLog
from django.db import transaction
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import action
from django.db.models import Q, Count
from tags.models import Tag
from rest_framework.permissions import IsAuthenticated
from workspaces.permissions import CanEditDocument,IsWorkspaceMember, IsWorkspaceAdmin,CanCreateDocument
from workspaces.models import Workspace
from core.validators import validate_uuid,validate_datetime
from rest_framework.exceptions import ValidationError
# Create your views here.
class DocumentViewSet(ModelViewSet):
    serializer_class = DocumentSerializer
    queryset = Document.objects.select_related('workspace', 'created_by').prefetch_related('tags').annotate(version_count=Count('versions'))

    def get_queryset(self):
        queryset = super().get_queryset()
        workspace_id = self.request.query_params.get('workspace')
        if workspace_id is not None:
            workspace_id = validate_uuid(workspace_id, 'workspace')
            queryset = queryset.filter(workspace_id=workspace_id)
        document_status = self.request.query_params.get('status')
        if document_status is not None:
            valid_statuses = Document.Status.values

            if document_status not in valid_statuses:
                raise ValidationError({
                    'status': f"Invalid status. Choose from: {', '.join(valid_statuses)}"
                })
            queryset = queryset.filter(status=document_status)

        document_tag = self.request.query_params.get('tag')
        if document_tag:
            queryset = queryset.filter(tags__name__icontains=document_tag)
        search_query = self.request.query_params.get('search')
        if search_query:
            queryset = queryset.filter(Q(title__icontains=search_query) | Q(content__icontains=search_query))
        queryset = queryset.filter(workspace__members__user=self.request.user)  # Ensure the user is a member of the workspace
        return queryset.distinct()


    @transaction.atomic
    def perform_create(self, serializer):
        document = serializer.save(created_by=self.request.user)# You can set the created_by field to the current user if you have authentication in place
        locked = Document.objects.select_for_update().get(pk=document.pk)
        version_number = locked.versions.count() + 1
        DocumentVersion.objects.create(document=locked, version_number=version_number, content=locked.content, saved_by=self.request.user)  # You can set the saved_by field to the current user if you have authentication in place
        document.version_count = version_number

    @transaction.atomic
    def perform_update(self, serializer):
        serializer.instance._audit_actor = self.request.user  # Set the actor for audit logging
        document = serializer.save()
        locked = Document.objects.select_for_update().get(pk=document.pk)
        version_number = locked.versions.count() + 1
        DocumentVersion.objects.create(document=locked, version_number=version_number, content=locked.content, saved_by=self.request.user)  # You can set the saved_by field to the current user if you have authentication in place
        document.version_count = version_number

    @action(detail=True, methods=['get'], url_path='versions')
    def list_versions(self, request, pk=None):
        document = self.get_object()
        versions = document.versions.all().order_by('-version_number')
        serializer = DocumentVersionSerializer(versions, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'], url_path='stats')
    def get_stats(self, request, pk=None):
        document = self.get_object()
        comment_count = document.comments.aggregate(total=Count('id'))['total']
        version_count = document.versions.aggregate(total=Count('id'))['total']
        contributor_id = document.versions.exclude(saved_by__isnull=True).values_list('saved_by_id', flat=True).distinct()
        contributor_count = contributor_id.count()
        return Response({
            'version_count': version_count,
            'contributor_count': contributor_count,
            'comment_count': comment_count
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='tags')
    def add_tag(self, request, pk=None):
        input_serializer = AddTagsSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        document = self.get_object()
        tag_ids = input_serializer.validated_data['tag_ids']
        if len(tag_ids) != len(set(tag_ids)):
            return Response({'error': 'Duplicate tag IDs provided.'}, status=status.HTTP_400_BAD_REQUEST)
        tags = Tag.objects.filter(id__in=tag_ids)
        existing_tag_ids = {str(tag.id) for tag in tags}
        requested_tag_ids = {str(tag_id) for tag_id in tag_ids}
        missing_tag_ids = requested_tag_ids - existing_tag_ids
        if missing_tag_ids:
            return Response({'error': f'Tags with IDs {missing_tag_ids} do not exist.'}, status=status.HTTP_404_NOT_FOUND)
        document.tags.add(*tags)
        return Response({'message': 'Tags added successfully.'}, status=status.HTTP_200_OK)

    def get_permissions(self):
        if self.action == 'list':
            permission_classes = [IsAuthenticated]
        elif self.action == 'retrieve':
            permission_classes = [IsWorkspaceMember]
        elif self.action == 'create':
            permission_classes = [CanCreateDocument]
        elif self.action in ['update','partial_update']:
            permission_classes = [CanEditDocument]
        elif self.action == 'destroy':
            permission_classes = [IsWorkspaceAdmin]
        elif self.action == 'add_tag':
            permission_classes = [CanEditDocument]
        else:
            permission_classes = [IsWorkspaceMember]
        return [permission() for permission in permission_classes]


class AuditLogViewSet(ReadOnlyModelViewSet):
    serializer_class = AuditLogSerializer
    queryset = AuditLog.objects.all()
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = super().get_queryset()
        admin_workspace_ids = self.request.user.workspace_memberships.filter(role='admin').values_list('workspace_id', flat=True)
        filtered_document_ids = Document.objects.filter(workspace_id__in=admin_workspace_ids).values_list('id', flat=True)
        queryset = queryset.filter(model_name='Document', object_id__in=filtered_document_ids)
        actor_id = self.request.query_params.get('actor')
        if actor_id is not None:
            actor_id = validate_uuid(actor_id, 'actor')
            queryset = queryset.filter(actor_id=actor_id)
        timestamp_from = self.request.query_params.get('from')
        timestamp_to = self.request.query_params.get('to')

        if timestamp_from is not None:
            timestamp_from = validate_datetime(timestamp_from, 'from')
            queryset = queryset.filter(timestamp__gte=timestamp_from)
        if timestamp_to is not None:
            timestamp_to = validate_datetime(timestamp_to, 'to')
            queryset = queryset.filter(timestamp__lte=timestamp_to)

        if timestamp_from and timestamp_to and timestamp_from > timestamp_to:
            raise ValidationError("'from' must be earlier than or equal to 'to'.")
        return queryset.order_by('-timestamp')
