from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied


def rol_requerido(*roles):
    """Deja pasar solo a usuarios con sesión iniciada y con alguno de los roles.

    Uso:
        @rol_requerido(Usuario.Rol.DEPENDENCIA)
        def publicar_vacante(request): ...
    """

    def decorador(vista):
        @wraps(vista)
        def envoltura(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if request.user.rol not in roles:
                raise PermissionDenied  # Django muestra el error 403
            return vista(request, *args, **kwargs)

        return envoltura

    return decorador
