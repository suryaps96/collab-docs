from rest_framework import serializers
from .models import Tag

class TagSerializer(serializers.ModelSerializer):
    documents = serializers.SerializerMethodField()

    class Meta:
        model = Tag
        fields = ['id', 'name', 'documents']
        read_only_fields = ['id', 'documents']

    def get_documents(self, obj):
        visible = getattr(obj, 'visible_documents', None)
        if visible is not None:
            return [str(document.id) for document in visible]
        user = self.context['request'].user
        return [
            str(document_id)
            for document_id in obj.documents.filter(
                workspace__members__user=user
            ).values_list('id', flat=True)
        ]