from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


class UsuarioManager(BaseUserManager):
    use_in_migrations = True

    def _crear(self, email, password, **extra):
        if not email:
            raise ValueError("El correo electrónico es obligatorio.")
        email = self.normalize_email(email).lower()
        usuario = self.model(email=email, **extra)
        usuario.set_password(password)  # guarda la contraseña cifrada, nunca en texto plano
        usuario.save(using=self._db)
        return usuario

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._crear(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("rol", Usuario.Rol.ADMIN)
        extra.setdefault("debe_cambiar_password", False)
        return self._crear(email, password, **extra)


class Usuario(AbstractBaseUser, PermissionsMixin):
    """Usuario del sistema. No se registra solo: la universidad crea su cuenta.

    Entra con correo y contraseña (no hay 'username').
    """

    class Rol(models.TextChoices):
        ESTUDIANTE = "estudiante", "Estudiante"
        DEPENDENCIA = "dependencia", "Dependencia"
        ADMIN = "admin", "Administrador"

    email = models.EmailField("correo electrónico", unique=True)
    nombre = models.CharField("nombre completo", max_length=150)
    rol = models.CharField(max_length=20, choices=Rol.choices, default=Rol.ESTUDIANTE)

    # Las cuentas nuevas traen una contraseña temporal: en el primer ingreso
    # se obliga a cambiarla (lo hace usuarios/middleware.py).
    debe_cambiar_password = models.BooleanField("debe cambiar su contraseña", default=True)

    is_active = models.BooleanField("activo", default=True)
    is_staff = models.BooleanField("acceso al admin de Django", default=False)
    date_joined = models.DateTimeField("fecha de alta", default=timezone.now)

    objects = UsuarioManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["nombre"]  # además del correo y la contraseña en createsuperuser

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"

    def __str__(self):
        return self.email

    @property
    def es_estudiante(self):
        return self.rol == self.Rol.ESTUDIANTE

    @property
    def es_dependencia(self):
        return self.rol == self.Rol.DEPENDENCIA

    @property
    def es_administrador(self):
        return self.rol == self.Rol.ADMIN

    def pagina_inicial(self):
        """Nombre de la URL a la que va cada rol después de iniciar sesión."""
        return {
            self.Rol.ADMIN: "panel_admin",
            self.Rol.ESTUDIANTE: "vacantes",
        }.get(self.rol, "inicio")
