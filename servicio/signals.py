from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Estudiante


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def crear_perfil_de_estudiante(sender, instance, created, **kwargs):
    """Cada cuenta nueva con rol estudiante recibe su perfil vacío automáticamente."""
    if created and instance.rol == "estudiante":
        Estudiante.objects.get_or_create(usuario=instance)
