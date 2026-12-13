from rest_framework import  serializers
from .models import Workspace, WorkspaceMember
from accounts.models import User

class WorkspaceSerializer(serializers.ModelSerializer):
    member_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Workspace
        fields = ['id', 'name', 'owner', 'is_active', 'created_at', 'member_count']
        read_only_fields = [
            'id', 'owner', 'created_at', 'member_count', 'is_active'
        ]

class WorkspaceMemberSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(queryset=User.objects.all())
    class Meta:
        model = WorkspaceMember
        fields = ['id', 'workspace', 'user', 'role', 'joined_at']
        read_only_fields = ['id','workspace', 'joined_at']