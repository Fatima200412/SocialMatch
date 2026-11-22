from django import forms
from django.contrib.auth.forms import (
    AuthenticationForm,
    BaseUserCreationForm,
    PasswordChangeForm,
    UserChangeForm,
)

from .models import Usuario


class BootstrapMixin:
    """Le pone las clases de Bootstrap a todos los campos."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            clase = "form-select" if isinstance(campo.widget, forms.Select) else "form-control"
            campo.widget.attrs["class"] = clase


class LoginForm(BootstrapMixin, AuthenticationForm):
    # AuthenticationForm llama "username" a su primer campo; aquí es el correo.
    username = forms.EmailField(
        label="Correo electrónico",
        widget=forms.EmailInput(attrs={"autofocus": True, "autocomplete": "email"}),
    )

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()


class CambiarPasswordForm(BootstrapMixin, PasswordChangeForm):
    """Cambio de contraseña. Al guardarlo se quita la marca de 'contraseña temporal'."""

    def save(self, commit=True):
        self.user.debe_cambiar_password = False
        return super().save(commit)


# ---- Formularios para el panel de administración de Django ----

class UsuarioCreationForm(BaseUserCreationForm):
    class Meta:
        model = Usuario
        fields = ("email", "nombre", "rol")


class UsuarioChangeForm(UserChangeForm):
    class Meta:
        model = Usuario
        fields = "__all__"
