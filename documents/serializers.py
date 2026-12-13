from rest_framework import serializers
from .models import Document,DocumentVersion, AuditLog

class DocumentSerializer(serializers.ModelSerializer):

    version_count = serializers.IntegerField(read_only=True)
    class Meta:
        model = Document
        fields = ['id', 'title', 'content', 'workspace', 'status', 'created_by', 'updated_at','version_count']
        read_only_fields = ['id', 'created_by', 'updated_at', 'version_count']

class DocumentVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentVersion
        fields = ['id', 'document', 'version_number', 'content', 'saved_by', 'saved_at']
        read_only_fields = ['id', 'document', 'version_number', 'saved_by', 'saved_at']

class AddTagsSerializer(serializers.Serializer):
    tag_ids = serializers.ListField(
        child=serializers.UUIDField(),
        allow_empty=False
    )

class AuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditLog
        fields = ['id', 'actor', 'action', 'model_name', 'object_id', 'timestamp']
        read_only_fields = fields