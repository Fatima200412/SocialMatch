from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .forms import UsuarioChangeForm, UsuarioCreationForm
from .models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    form = UsuarioChangeForm
    add_form = UsuarioCreationForm

    ordering = ("email",)
    list_display = ("email", "nombre", "rol", "is_active", "debe_cambiar_password")
    list_filter = ("rol", "is_active", "is_staff")
    search_fields = ("email", "nombre")

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Información", {"fields": ("nombre", "rol", "debe_cambiar_password")}),
        ("Permisos", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Fechas", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "nombre", "rol", "password1", "password2"),
        }),
    )
