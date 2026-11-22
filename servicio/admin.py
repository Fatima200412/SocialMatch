from django.contrib import admin

from .models import Carrera, Dependencia, Estudiante, Habilidad, Postulacion, Vacante

admin.site.register(Carrera)
admin.site.register(Habilidad)


@admin.register(Dependencia)
class DependenciaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "contacto_nombre", "contacto_email", "activa")
    list_filter = ("activa",)
    search_fields = ("nombre", "contacto_nombre")


@admin.register(Estudiante)
class EstudianteAdmin(admin.ModelAdmin):
    list_display = ("usuario", "carrera")
    list_filter = ("carrera",)
    search_fields = ("usuario__email", "usuario__nombre")
    filter_horizontal = ("habilidades",)


@admin.register(Vacante)
class VacanteAdmin(admin.ModelAdmin):
    list_display = ("titulo", "dependencia", "cupos", "publicada", "fecha_inicio", "fecha_fin")
    list_filter = ("publicada", "dependencia")
    search_fields = ("titulo", "dependencia__nombre")
    filter_horizontal = ("habilidades",)


@admin.register(Postulacion)
class PostulacionAdmin(admin.ModelAdmin):
    """Solo lectura: aceptar/rechazar pasa por las reglas de services.py, no por aquí."""

    list_display = ("estudiante", "vacante", "estado", "porcentaje_match", "fecha")
    list_filter = ("estado",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
