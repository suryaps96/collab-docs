from django.db import models
import uuid
from documents.models import Document

# Create your models here.

class Tag(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True)
    documents = models.ManyToManyField(Document, blank=True, related_name='tags')

    def __str__(self):
        return self.name