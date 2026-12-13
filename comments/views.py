from rest_framework.viewsets import ModelViewSet
from .models import Comment
from .serializers import CommentSerializer
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from workspaces.permissions import CanAccessComment
from core.validators import validate_uuid

# Create your views here.

class CommentViewSet(ModelViewSet):
    serializer_class = CommentSerializer
    queryset = Comment.objects.select_related('document', 'author', 'parent').all()

    def perform_create(self,serializer):

        serializer.save(author=self.request.user)  # Set the author to the current user

    @action(detail=True, methods=['get'], url_path='replies')
    def get_replies(self, request, pk=None):
        comment = self.get_object()
        replies = comment.replies.select_related('author', 'parent', 'document').all()
        serializer = CommentSerializer(replies, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)



    def get_queryset(self):
        queryset = super().get_queryset()
        queryset = queryset.filter(document__workspace__members__user=self.request.user)  # Ensure the user is a member of the workspace
        document_id = self.request.query_params.get('document_id')
        document_field = 'document_id'
        if document_id is None and 'document' in self.request.query_params:
            document_id = self.request.query_params.get('document')
            document_field = 'document'
        parent_id = self.request.query_params.get('parent')
        author_id = self.request.query_params.get('author')
        search = self.request.query_params.get('search')
        if parent_id is not None:
            parent_id = validate_uuid(parent_id, 'parent')
            queryset = queryset.filter(parent_id=parent_id)
        if author_id is not None:
            author_id = validate_uuid(author_id, 'author')
            queryset = queryset.filter(author_id=author_id)
        if search:
            queryset = queryset.filter(content__icontains=search)
        if document_id is not None:
            document_id = validate_uuid(document_id, document_field)
            queryset = queryset.filter(document_id=document_id)
        return queryset

    def get_permissions(self):
        if self.action == 'list':
            permission_classes = [IsAuthenticated]
        else:
            permission_classes = [CanAccessComment]
        return [permission() for permission in permission_classes]
