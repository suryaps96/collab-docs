from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Document, AuditLog

@receiver(post_save, sender=Document)
def create_audit_log(sender, instance, created, **kwargs):
    if created:
        action = 'created'
    else:
        action = 'updated'
    actor = getattr(instance, '_audit_actor', None)

    if actor is None:
        actor = instance.created_by

    AuditLog.objects.create(
        actor=actor,
        action=action,
        model_name='Document',
        object_id=instance.id
    )
