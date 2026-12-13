from django.db.models import Prefetch
from rest_framework.viewsets import ModelViewSet
from .models import Tag
from .serializers import TagSerializer
from rest_framework.permissions import IsAuthenticated
from core.validators import validate_uuid
from documents.models import Document


# Create your views here.

class TagViewSet(ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = TagSerializer


    def get_queryset(self):
        visible_documents = Document.objects.filter(
            workspace__members__user=self.request.user
        ).only('id')
        queryset = Tag.objects.filter(
            documents__workspace__members__user=self.request.user
        ).prefetch_related(
            Prefetch('documents', queryset=visible_documents, to_attr='visible_documents')
        ).distinct()

        document_id = self.request.query_params.get('document')
        name = self.request.query_params.get('name')

        if document_id is not None:
            document_id = validate_uuid(document_id, 'document')
            queryset = queryset.filter(documents__id=document_id)

        if name:
            queryset = queryset.filter(name__icontains=name)

        return queryset.distinct()
