from django import forms
from django.db.models import Q

from .models import Dependencia, Estudiante, Vacante


def _estilizar(form):
    """Clases de Bootstrap para todos los campos (las casillas se dibujan a mano en la plantilla)."""
    for campo in form.fields.values():
        w = campo.widget
        if isinstance(w, (forms.CheckboxSelectMultiple, forms.CheckboxInput)):
            continue
        clase = "form-select" if isinstance(w, forms.Select) else "form-control"
        w.attrs["class"] = f"{w.attrs.get('class', '')} {clase}".strip()


class PerfilForm(forms.ModelForm):
    """Foto, carrera (lista desplegable) y habilidades (casillas que se ven como 'pills')."""

    class Meta:
        model = Estudiante
        fields = ["foto", "carrera", "habilidades"]
        labels = {
            "foto": "Foto de perfil",
            "carrera": "Tu carrera",
            "habilidades": "Tus habilidades",
        }
        widgets = {
            "foto": forms.ClearableFileInput(attrs={"class": "form-control", "accept": "image/*"}),
            "carrera": forms.Select(attrs={"class": "form-select form-select-lg"}),
            "habilidades": forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["foto"].required = False
        self.fields["carrera"].required = True
        self.fields["carrera"].empty_label = "Selecciona tu carrera"
        self.fields["habilidades"].required = False

class ComentarioForm(forms.Form):
    """Cómo le fue al estudiante en su servicio."""

    calificacion = forms.TypedChoiceField(
        label="Calificación (opcional)",
        required=False,
        coerce=int,
        empty_value=None,
        choices=[
            ("", "Sin calificación"),
            ("5", "5 · Excelente"),
            ("4", "4 · Muy bien"),
            ("3", "3 · Bien"),
            ("2", "2 · Regular"),
            ("1", "1 · Mal"),
        ],
    )
    comentario = forms.CharField(
        label="Tu comentario",
        max_length=1000,
        widget=forms.Textarea(attrs={"rows": 4, "placeholder": "¿Qué hiciste? ¿Qué aprendiste? ¿Lo recomendarías?"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _estilizar(self)


class VacanteForm(forms.ModelForm):
    """Captura de una vacante por el administrador."""

    class Meta:
        model = Vacante
        fields = [
            "dependencia", "titulo", "descripcion", "cupos", "horas",
            "fecha_inicio", "fecha_fin", "habilidades", "porcentaje_minimo", "publicada",
        ]
        labels = {"habilidades": "Habilidades que se piden", "publicada": "Publicar para que los estudiantes la vean"}
        widgets = {
            "descripcion": forms.Textarea(attrs={"rows": 4}),
            "fecha_inicio": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "fecha_fin": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "habilidades": forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Solo dependencias activas (más la actual, si se está editando una inactiva).
        self.fields["dependencia"].queryset = Dependencia.objects.filter(
            Q(activa=True) | Q(pk=self.instance.dependencia_id)
        )
        self.fields["dependencia"].empty_label = "Selecciona la dependencia"
        self.fields["habilidades"].required = False
        _estilizar(self)

    def clean_cupos(self):
        cupos = self.cleaned_data["cupos"]
        if self.instance.pk and cupos < self.instance.cupos_ocupados:
            raise forms.ValidationError(
                f"Ya hay {self.instance.cupos_ocupados} estudiantes aceptados; los cupos no pueden ser menos."
            )
        return cupos


class DependenciaForm(forms.ModelForm):
    class Meta:
        model = Dependencia
        fields = ["nombre", "descripcion", "contacto_nombre", "contacto_email", "contacto_telefono", "activa"]
        labels = {
            "contacto_nombre": "Responsable / profesor a cargo",
            "contacto_email": "Correo del responsable",
            "contacto_telefono": "Teléfono del responsable",
            "activa": "Dependencia activa (puede tener vacantes nuevas)",
        }
        widgets = {"descripcion": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _estilizar(self)
