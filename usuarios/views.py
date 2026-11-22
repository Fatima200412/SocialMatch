from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy

from .forms import CambiarPasswordForm, LoginForm


class IniciarSesionView(LoginView):
    """Login con correo. Cada rol aterriza en su propio panel."""

    template_name = "usuarios/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def get_default_redirect_url(self):
        # Se usa solo si la URL no trae ?next=...
        return reverse(self.request.user.pagina_inicial())


class CambiarPasswordView(PasswordChangeView):
    template_name = "usuarios/cambiar_password.html"
    form_class = CambiarPasswordForm
    success_url = reverse_lazy("mi_panel")

    def form_valid(self, form):
        messages.success(self.request, "Tu contraseña fue actualizada.")
        return super().form_valid(form)


@login_required
def mi_panel(request):
    """Manda a cada usuario a su panel según su rol."""
    return redirect(request.user.pagina_inicial())
