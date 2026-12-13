from rest_framework import serializers
from .models import Comment

class CommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ['id', 'document', 'author', 'content', 'parent', 'created_at']
        read_only_fields = ['id', 'author', 'created_at']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance is not None:
            self.fields['document'].read_only = True

    def validate(self, attrs):
        if self.instance:
            document = self.instance.document
        else:
            document = attrs.get('document')
        parent = attrs.get('parent')

        if parent and parent.document_id != document.id:
            raise serializers.ValidationError(
                "Parent comment must belong to the same document."
            )

        return attrs