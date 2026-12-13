from django.apps import AppConfig


class DocumentsConfig(AppConfig):
    name = 'documents'
    def ready(self):
        import documents.signals  # Import signals to ensure they are registered
