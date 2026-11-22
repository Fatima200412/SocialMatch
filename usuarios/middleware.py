from django.conf import settings
from django.shortcuts import redirect
from django.urls import reverse


class CambioPasswordObligatorioMiddleware:
    """Si la cuenta tiene contraseña temporal, solo deja ver la pantalla de cambiarla."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        usuario = request.user
        if usuario.is_authenticated and usuario.debe_cambiar_password:
            permitidas = (reverse("cambiar_password"), reverse("logout"))
            es_estatico = request.path.startswith(settings.STATIC_URL)
            if request.path not in permitidas and not es_estatico:
                return redirect("cambiar_password")
        return self.get_response(request)
