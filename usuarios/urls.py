from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

urlpatterns = [
    path("login/", views.IniciarSesionView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),  # solo acepta POST
    path("cambiar-contrasena/", views.CambiarPasswordView.as_view(), name="cambiar_password"),
    path("panel/", views.mi_panel, name="mi_panel"),
]
