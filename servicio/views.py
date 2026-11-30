from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from usuarios.decorators import rol_requerido
from usuarios.models import Usuario

from .forms import ComentarioForm, DependenciaForm, PerfilForm, VacanteForm
from .matching import vacantes_con_match
from .models import ESTADOS_ACTIVOS, Dependencia, Estudiante, Postulacion, Vacante
from .services import PostulacionError, aceptar, cancelar, comentar, postular, rechazar

SOLO_ESTUDIANTES = rol_requerido(Usuario.Rol.ESTUDIANTE)
SOLO_ADMIN = rol_requerido(Usuario.Rol.ADMIN)


def _color(porcentaje):
    """Color de la barra de compatibilidad (el número siempre se muestra también)."""
    if porcentaje >= 70:
        return "bg-success"
    if porcentaje >= 40:
        return "bg-warning"
    return "bg-secondary"


def _opiniones_por_vacante(vacante_ids):
    """Comentarios visibles de quienes ya hicieron su servicio en cada vacante.

    Una sola consulta. Devuelve {vacante_id: {total, promedio, lista (los 10 más recientes)}}.
    """
    filas = (
        Postulacion.objects.filter(
            estado=Postulacion.Estado.ACEPTADA,
            vacante_id__in=vacante_ids,
            comentario_oculto=False,
        )
        .exclude(comentario="")
        .select_related("vacante", "estudiante__carrera")
        .order_by("-fecha_comentario")
    )
    por_vacante = {}
    for p in filas:
        por_vacante.setdefault(p.vacante_id, []).append(p)

    resultado = {}
    for vacante_id, lista in por_vacante.items():
        notas = [p.calificacion for p in lista if p.calificacion]
        resultado[vacante_id] = {
            "total": len(lista),
            "promedio": round(sum(notas) / len(notas), 1) if notas else None,
            "lista": lista[:10],
        }
    return resultado


def _estado_del_boton(resultado, activa):
    """Qué botón lleva la tarjeta de una vacante, según la situación del estudiante."""
    if activa and activa.vacante_id == resultado.vacante.id:
        return "mia"
    if resultado.cupos_disponibles == 0:
        return "llena"
    if activa:
        return "ocupado"
    if not resultado.cumple_minimo:
        return "minimo"
    return "disponible"


# ---------------------------------------------------------------- estudiante

@SOLO_ESTUDIANTES
def vacantes(request):
    perfil = Estudiante.de(request.user)
    mis_habilidades = set(perfil.habilidades.values_list("id", flat=True))
    activa = (
        perfil.postulaciones.filter(estado__in=ESTADOS_ACTIVOS)
        .select_related("vacante__dependencia")
        .first()
    )

    # Las vacantes cuyo periodo ya terminó no se ofrecen; solo se deja la que el estudiante ya tiene.
    resultados = [
        r for r in vacantes_con_match(perfil)
        if not r.vacante.finalizada or (activa and activa.vacante_id == r.vacante.id)
    ]
    opiniones = _opiniones_por_vacante({r.vacante.id for r in resultados})

    tarjetas = [
        {
            "vacante": r.vacante,
            "opiniones": opiniones.get(r.vacante.id),
            "porcentaje": r.porcentaje,
            "color": _color(r.porcentaje),
            "cupos_disponibles": r.cupos_disponibles,
            "habilidades": [
                {"nombre": h.nombre, "tiene": h.id in mis_habilidades}
                for h in r.vacante.habilidades.all()
            ],
            "boton": _estado_del_boton(r, activa),
        }
        for r in resultados
    ]

    # Si su última postulación fue rechazada, se le muestra el motivo.
    rechazada = None
    if not activa:
        ultima = perfil.postulaciones.select_related("vacante__dependencia").first()
        if ultima and ultima.estado == Postulacion.Estado.RECHAZADA:
            rechazada = ultima

    return render(
        request,
        "vacantes.html",
        {
            "tarjetas": tarjetas,
            "activa": activa,
            "rechazada": rechazada,
            "sin_habilidades": not mis_habilidades,
        },
    )


@SOLO_ESTUDIANTES
@require_POST
def postularme(request, vacante_id):
    perfil = Estudiante.de(request.user)
    try:
        postulacion = postular(perfil, vacante_id)
    except PostulacionError as error:
        messages.error(request, str(error))
    else:
        messages.success(
            request,
            f"Te postulaste a «{postulacion.vacante.titulo}». Un administrador revisará tu solicitud.",
        )
    return redirect("vacantes")


@SOLO_ESTUDIANTES
@require_POST
def cancelar_postulacion(request, postulacion_id):
    perfil = Estudiante.de(request.user)
    try:
        cancelar(postulacion_id, perfil)
    except PostulacionError as error:
        messages.error(request, str(error))
    else:
        messages.success(request, "Cancelaste tu postulación. Ya puedes postularte a otra vacante.")
    return redirect("vacantes")


@SOLO_ESTUDIANTES
def perfil(request):
    estudiante = Estudiante.de(request.user)
    if request.method == "POST":
        form = PerfilForm(request.POST, request.FILES, instance=estudiante)
        if form.is_valid():
            form.save()
            messages.success(request, "Perfil actualizado. Así quedaron tus coincidencias.")
            return redirect("vacantes")
    else:
        form = PerfilForm(instance=estudiante)
    return render(request, "perfil.html", {"form": form})

@SOLO_ESTUDIANTES
def mi_servicio(request):
    """Estado de su postulación; si fue aceptado, datos de la dependencia y comentarios."""
    perfil = Estudiante.de(request.user)
    todas = list(perfil.postulaciones.select_related("vacante__dependencia"))
    actual = next((p for p in todas if p.estado in ESTADOS_ACTIVOS), None)
    anteriores = [p for p in todas if p is not actual and p.estado != Postulacion.Estado.PENDIENTE]

    form = None
    if actual and actual.estado == Postulacion.Estado.ACEPTADA:
        if request.method == "POST":
            form = ComentarioForm(request.POST)
            if form.is_valid():
                try:
                    comentar(actual.pk, perfil, form.cleaned_data["comentario"], form.cleaned_data["calificacion"])
                except PostulacionError as error:
                    messages.error(request, str(error))
                else:
                    messages.success(request, "Guardamos tu comentario. ¡Gracias por contarnos!")
                    return redirect("mi_servicio")
        else:
            form = ComentarioForm(initial={"comentario": actual.comentario, "calificacion": actual.calificacion})

    return render(
        request, "mi_servicio.html", {"actual": actual, "anteriores": anteriores, "form": form}
    )


# ------------------------------------------------------------- administrador

@SOLO_ADMIN
def panel_admin(request):
    pendientes = (
        Postulacion.objects.filter(estado=Postulacion.Estado.PENDIENTE)
        .select_related("estudiante__usuario", "estudiante__carrera", "vacante__dependencia")
        .prefetch_related("estudiante__habilidades")
        .annotate(
            ocupados=Count(
                "vacante__postulaciones",
                filter=Q(vacante__postulaciones__estado=Postulacion.Estado.ACEPTADA),
            )
        )
        .order_by("fecha")
    )
    filas = list(pendientes)
    for p in filas:
        p.libres = max(p.vacante.cupos - p.ocupados, 0)
        p.color = _color(p.porcentaje_match)
    return render(request, "panel_admin.html", {"pendientes": filas})


@SOLO_ADMIN
@require_POST
def aceptar_postulacion(request, postulacion_id):
    try:
        p = aceptar(postulacion_id)
    except PostulacionError as error:
        messages.error(request, str(error))
    else:
        messages.success(
            request, f"Aceptaste a {p.estudiante.usuario.nombre} en «{p.vacante.titulo}»."
        )
    return redirect("panel_admin")


@SOLO_ADMIN
@require_POST
def rechazar_postulacion(request, postulacion_id):
    nota = request.POST.get("nota", "").strip()
    if not nota:
        messages.error(request, "Escribe el motivo del rechazo; el estudiante lo va a ver.")
        return redirect("panel_admin")
    try:
        p = rechazar(postulacion_id, nota)
    except PostulacionError as error:
        messages.error(request, str(error))
    else:
        messages.success(
            request, f"Rechazaste la postulación de {p.estudiante.usuario.nombre}."
        )
    return redirect("panel_admin")


@SOLO_ADMIN
def historial(request):
    """Postulaciones ya resueltas, con el motivo de rechazo y los comentarios de los estudiantes."""
    Estado = Postulacion.Estado
    filtro = request.GET.get("estado", "")
    filas = (
        Postulacion.objects.exclude(estado=Estado.PENDIENTE)
        .select_related("estudiante__usuario", "estudiante__carrera", "vacante__dependencia")
        .order_by("-fecha_resolucion", "-fecha")
    )
    if filtro in (Estado.ACEPTADA, Estado.RECHAZADA, Estado.CANCELADA):
        filas = filas.filter(estado=filtro)
    else:
        filtro = ""
    return render(request, "historial.html", {"filas": filas, "filtro": filtro})


@SOLO_ADMIN
def admin_vacantes(request):
    vacantes = (
        Vacante.objects.select_related("dependencia")
        .annotate(
            ocupados=Count("postulaciones", filter=Q(postulaciones__estado=Postulacion.Estado.ACEPTADA)),
            pendientes=Count("postulaciones", filter=Q(postulaciones__estado=Postulacion.Estado.PENDIENTE)),
        )
        .order_by("-creada")
    )
    return render(request, "admin_vacantes.html", {"vacantes": vacantes})


def _formulario_vacante(request, instancia=None):
    if request.method == "POST":
        form = VacanteForm(request.POST, instance=instancia)
        if form.is_valid():
            v = form.save()
            messages.success(request, f"Vacante «{v.titulo}» guardada" + (" y publicada." if v.publicada else " (sin publicar)."))
            return redirect("admin_vacantes")
    else:
        form = VacanteForm(instance=instancia)
    return render(request, "vacante_form.html", {"form": form, "vacante": instancia})


@SOLO_ADMIN
def vacante_nueva(request):
    return _formulario_vacante(request)


@SOLO_ADMIN
def vacante_editar(request, vacante_id):
    return _formulario_vacante(request, get_object_or_404(Vacante, pk=vacante_id))


@SOLO_ADMIN
@require_POST
def vacante_publicar(request, vacante_id):
    v = get_object_or_404(Vacante, pk=vacante_id)
    v.publicada = not v.publicada
    v.save(update_fields=["publicada"])
    messages.success(
        request, f"«{v.titulo}» ahora está " + ("publicada." if v.publicada else "oculta para los estudiantes.")
    )
    return redirect("admin_vacantes")


@SOLO_ADMIN
def admin_dependencias(request):
    dependencias = Dependencia.objects.annotate(total_vacantes=Count("vacantes"))
    return render(request, "admin_dependencias.html", {"dependencias": dependencias})


def _formulario_dependencia(request, instancia=None):
    if request.method == "POST":
        form = DependenciaForm(request.POST, instance=instancia)
        if form.is_valid():
            d = form.save()
            messages.success(request, f"Dependencia «{d.nombre}» guardada.")
            return redirect("admin_dependencias")
    else:
        form = DependenciaForm(instance=instancia)
    return render(request, "dependencia_form.html", {"form": form, "dependencia": instancia})


@SOLO_ADMIN
def dependencia_nueva(request):
    return _formulario_dependencia(request)


@SOLO_ADMIN
def dependencia_editar(request, dependencia_id):
    return _formulario_dependencia(request, get_object_or_404(Dependencia, pk=dependencia_id))


@SOLO_ADMIN
@require_POST
def comentario_visibilidad(request, postulacion_id):
    """Oculta (o vuelve a mostrar) el comentario de un estudiante a los demás estudiantes."""
    p = get_object_or_404(Postulacion, pk=postulacion_id, estado=Postulacion.Estado.ACEPTADA)
    if not p.comentario:
        messages.error(request, "Esa postulación no tiene comentario.")
    else:
        p.comentario_oculto = not p.comentario_oculto
        p.save(update_fields=["comentario_oculto"])
        messages.success(
            request,
            "El comentario ya no lo ven los estudiantes." if p.comentario_oculto
            else "El comentario vuelve a mostrarse a los estudiantes.",
        )
    return redirect("historial")
