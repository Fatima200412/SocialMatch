from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Carrera(models.Model):
    nombre = models.CharField(max_length=120, unique=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Habilidad(models.Model):
    """Catálogo único de habilidades (Python, JavaScript, Excel, Redacción…).

    Estudiantes y vacantes usan este mismo catálogo; el porcentaje de
    compatibilidad sale de comparar ambas listas.
    """

    nombre = models.CharField(max_length=80, unique=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name_plural = "habilidades"

    def __str__(self):
        return self.nombre


class Dependencia(models.Model):
    """Lugar donde se hace el servicio. No inicia sesión: la captura el administrador."""

    nombre = models.CharField(max_length=150, unique=True)
    descripcion = models.TextField(blank=True)
    contacto_nombre = models.CharField(max_length=150, blank=True)
    contacto_email = models.EmailField(blank=True)
    contacto_telefono = models.CharField(max_length=30, blank=True)
    activa = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Estudiante(models.Model):
    """Perfil del alumno. Nombre y correo viven en Usuario; aquí va lo propio del servicio."""

    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="estudiante",
        limit_choices_to={"rol": "estudiante"},
    )
    carrera = models.ForeignKey(
        Carrera, null=True, blank=True, on_delete=models.PROTECT, related_name="estudiantes"
    )
    habilidades = models.ManyToManyField(Habilidad, blank=True, related_name="estudiantes")

    foto = models.ImageField(upload_to="fotos_perfil/", blank=True, null=True)

    def __str__(self):
        return f"{self.usuario.nombre} ({self.usuario.email})"

    @classmethod
    def de(cls, usuario):
        """Perfil del usuario; lo crea si todavía no existe."""
        perfil, _ = cls.objects.get_or_create(usuario=usuario)
        return perfil


class Vacante(models.Model):
    dependencia = models.ForeignKey(Dependencia, on_delete=models.PROTECT, related_name="vacantes")
    titulo = models.CharField(max_length=150)
    descripcion = models.TextField("actividades", help_text="Breve descripción de lo que se hace.")
    cupos = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    horas = models.PositiveSmallIntegerField(default=480, validators=[MinValueValidator(1)])
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    habilidades = models.ManyToManyField(
        Habilidad,
        blank=True,
        related_name="vacantes",
        help_text="Habilidades que se piden. Con ellas se calcula el porcentaje de compatibilidad.",
    )
    porcentaje_minimo = models.PositiveSmallIntegerField(
        "porcentaje mínimo para postularse",
        default=0,
        validators=[MaxValueValidator(100)],
        help_text="0 = sin requisito: cualquier estudiante puede postularse.",
    )
    publicada = models.BooleanField(default=False)
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creada"]

    def __str__(self):
        return f"{self.titulo} · {self.dependencia}"

    def clean(self):
        if self.fecha_inicio and self.fecha_fin and self.fecha_fin < self.fecha_inicio:
            raise ValidationError({"fecha_fin": (
                "La fecha de fin no puede ser anterior a la de inicio "
                f"({self.fecha_inicio:%d/%m/%Y}). Si quieres que la vacante ya aparezca como finalizada, "
                "cambia también la fecha de inicio a una anterior."
            )})

    @property
    def finalizada(self):
        """El periodo ya terminó (el último día todavía cuenta como vigente)."""
        return self.fecha_fin < timezone.localdate()

    @property
    def cupos_ocupados(self):
        return self.postulaciones.filter(estado=Postulacion.Estado.ACEPTADA).count()

    @property
    def cupos_disponibles(self):
        return max(self.cupos - self.cupos_ocupados, 0)

    @property
    def llena(self):
        return self.cupos_disponibles == 0


# Una postulación "activa" ocupa el único lugar que tiene el estudiante.
ESTADOS_ACTIVOS = ("pendiente", "aceptada")


class Postulacion(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        ACEPTADA = "aceptada", "Aceptada"
        RECHAZADA = "rechazada", "Rechazada"
        CANCELADA = "cancelada", "Cancelada"

    estudiante = models.ForeignKey(Estudiante, on_delete=models.CASCADE, related_name="postulaciones")
    vacante = models.ForeignKey(Vacante, on_delete=models.PROTECT, related_name="postulaciones")
    estado = models.CharField(max_length=20, choices=Estado.choices, default=Estado.PENDIENTE)
    # Se guarda el porcentaje que tenía al postularse, para que el administrador lo vea
    # aunque después el estudiante cambie sus habilidades.
    porcentaje_match = models.PositiveSmallIntegerField()
    nota = models.CharField(max_length=255, blank=True)
    fecha = models.DateTimeField(auto_now_add=True)
    fecha_resolucion = models.DateTimeField(null=True, blank=True)

    # Lo que el estudiante cuenta de su servicio (solo si fue aceptado).
    comentario = models.TextField("cómo te fue en el servicio", blank=True)
    calificacion = models.PositiveSmallIntegerField(
        "calificación", null=True, blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    fecha_comentario = models.DateTimeField(null=True, blank=True)
    # El administrador puede ocultar un comentario inapropiado a los demás estudiantes.
    comentario_oculto = models.BooleanField("comentario oculto a estudiantes", default=False)

    class Meta:
        ordering = ["-fecha"]
        verbose_name = "postulación"
        verbose_name_plural = "postulaciones"
        constraints = [
            # La base de datos misma impide tener dos postulaciones activas,
            # aunque dos clics lleguen al mismo tiempo.
            models.UniqueConstraint(
                fields=["estudiante"],
                condition=Q(estado__in=ESTADOS_ACTIVOS),
                name="una_postulacion_activa_por_estudiante",
            )
        ]

    def __str__(self):
        return f"{self.estudiante} → {self.vacante} ({self.get_estado_display()})"
