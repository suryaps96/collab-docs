
from .models import Workspace,WorkspaceMember
from .serializers import WorkspaceMemberSerializer, WorkspaceSerializer
from rest_framework.viewsets import ModelViewSet
from django.db import transaction,IntegrityError
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Count
from rest_framework.permissions import IsAuthenticated
from .permissions import IsWorkspaceAdmin, IsWorkspaceMember

# Create your views here.

class WorkspaceViewSet(ModelViewSet):
    serializer_class = WorkspaceSerializer
    def get_queryset(self):
        return Workspace.objects.select_related('owner').filter(members__user=self.request.user).annotate(member_count=Count('members', distinct=True)).distinct()

    @transaction.atomic
    def perform_create(self, serializer):
        workspace = serializer.save(owner=self.request.user)  # Set the owner to the current user
        WorkspaceMember.objects.create(workspace=workspace, user=workspace.owner, role=WorkspaceMember.Roles.ADMIN)

    @action(detail=True, methods=['post','get'], url_path='members')
    def manage_members(self, request, pk=None):
       if request.method == 'POST':
         workspace = self.get_object()
         serializer = WorkspaceMemberSerializer(data=request.data)
         serializer.is_valid(raise_exception=True)

         try:
            with transaction.atomic():
             serializer.save(workspace=workspace)
         except IntegrityError:
            return Response({'error': 'Member already exists.'}, status=status.HTTP_409_CONFLICT)

         return Response(serializer.data, status=status.HTTP_201_CREATED)
       elif request.method == 'GET':
            workspace = self.get_object()
            members = workspace.members.select_related('user').all()
            serializer = WorkspaceMemberSerializer(members, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'], url_path='summary')
    def summary(self, request, pk=None):
        workspace = self.get_object()
        member_count = workspace.members.aggregate(total = Count('id'))['total']
        document_count = workspace.documents.aggregate(total = Count('id'))['total']
        comments_count = workspace.documents.aggregate(total = Count('comments'))['total']
        return Response({'member_count': member_count, 'document_count': document_count, 'comments_count': comments_count}, status=status.HTTP_200_OK)

    def get_permissions(self):

        if self.action == 'create':
            permission_classes = [IsAuthenticated]

        elif self.action == 'manage_members':
           if self.request.method == 'POST':
                permission_classes = [IsWorkspaceAdmin]
           else:
                permission_classes = [IsWorkspaceMember]
        elif self.action in ['summary','retrieve']:
            permission_classes = [IsWorkspaceMember]
        elif self.action in ['update', 'partial_update', 'destroy']:
            permission_classes = [IsWorkspaceAdmin]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]
