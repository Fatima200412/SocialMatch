"""Reglas del negocio: postularse, cancelar, aceptar y rechazar.

Las vistas solo llaman a estas funciones; así las reglas viven en un solo lugar
y se pueden probar sin pantallas. Las que modifican datos van dentro de una
transacción y bloquean la fila de la vacante, para que dos personas actuando
a la vez no puedan pasarse del cupo.
"""
from django.db import IntegrityError, transaction
from django.utils import timezone

from .matching import calcular_porcentaje
from .models import ESTADOS_ACTIVOS, Postulacion, Vacante

Estado = Postulacion.Estado


class PostulacionError(Exception):
    """Error de regla de negocio; el mensaje se puede mostrar al usuario."""


def postular(estudiante, vacante_id):
    try:
        with transaction.atomic():
            try:
                vacante = Vacante.objects.select_for_update().get(pk=vacante_id, publicada=True)
            except Vacante.DoesNotExist:
                raise PostulacionError("Esa vacante no está disponible.")

            if vacante.finalizada:
                raise PostulacionError("El periodo de esta vacante ya terminó; ya no recibe postulaciones.")

            if vacante.llena:
                raise PostulacionError("La vacante ya no tiene cupos.")

            if Postulacion.objects.filter(estudiante=estudiante, estado__in=ESTADOS_ACTIVOS).exists():
                raise PostulacionError(
                    "Ya tienes una postulación activa. Cancélala si quieres postularte a otra vacante."
                )

            porcentaje = calcular_porcentaje(
                estudiante.habilidades.values_list("id", flat=True),
                vacante.habilidades.values_list("id", flat=True),
            )
            if porcentaje < vacante.porcentaje_minimo:
                raise PostulacionError(
                    f"Esta vacante pide al menos {vacante.porcentaje_minimo} % de compatibilidad "
                    f"y tu perfil tiene {porcentaje} %. Agrega tus habilidades en tu perfil."
                )

            return Postulacion.objects.create(
                estudiante=estudiante, vacante=vacante, porcentaje_match=porcentaje
            )
    except IntegrityError:
        # Red de seguridad: la restricción de la base de datos detectó otra postulación activa.
        raise PostulacionError("Ya tienes una postulación activa.")


def cancelar(postulacion_id, estudiante):
    """El estudiante cancela su propia postulación mientras está pendiente."""
    with transaction.atomic():
        try:
            p = Postulacion.objects.select_for_update().get(pk=postulacion_id, estudiante=estudiante)
        except Postulacion.DoesNotExist:
            raise PostulacionError("No se encontró la postulación.")
        if p.estado != Estado.PENDIENTE:
            raise PostulacionError("Solo se puede cancelar una postulación pendiente.")
        p.estado = Estado.CANCELADA
        p.fecha_resolucion = timezone.now()
        p.save(update_fields=["estado", "fecha_resolucion"])
        return p


def aceptar(postulacion_id):
    """El administrador acepta. Si con esto la vacante se llena, las demás pendientes se rechazan."""
    with transaction.atomic():
        try:
            vacante_id = Postulacion.objects.values_list("vacante_id", flat=True).get(pk=postulacion_id)
        except Postulacion.DoesNotExist:
            raise PostulacionError("No se encontró la postulación.")

        vacante = Vacante.objects.select_for_update().get(pk=vacante_id)  # candado
        p = Postulacion.objects.get(pk=postulacion_id)  # estado actualizado, ya con el candado

        if p.estado != Estado.PENDIENTE:
            raise PostulacionError("Esta postulación ya fue resuelta.")
        if vacante.llena:
            raise PostulacionError("La vacante ya no tiene cupos.")

        ahora = timezone.now()
        p.estado = Estado.ACEPTADA
        p.fecha_resolucion = ahora
        p.save(update_fields=["estado", "fecha_resolucion"])

        if vacante.llena:
            vacante.postulaciones.filter(estado=Estado.PENDIENTE).update(
                estado=Estado.RECHAZADA, nota="La vacante se llenó.", fecha_resolucion=ahora
            )
        return p


def rechazar(postulacion_id, nota=""):
    with transaction.atomic():
        try:
            p = Postulacion.objects.select_for_update().get(pk=postulacion_id)
        except Postulacion.DoesNotExist:
            raise PostulacionError("No se encontró la postulación.")
        if p.estado != Estado.PENDIENTE:
            raise PostulacionError("Esta postulación ya fue resuelta.")
        p.estado = Estado.RECHAZADA
        p.nota = nota[:255]
        p.fecha_resolucion = timezone.now()
        p.save(update_fields=["estado", "nota", "fecha_resolucion"])
        return p


def comentar(postulacion_id, estudiante, comentario, calificacion=None):
    """El estudiante cuenta cómo le fue. Solo en una postulación aceptada y suya.

    Puede volver a enviarlo para corregirlo; se guarda la última versión.
    """
    comentario = (comentario or "").strip()
    if not comentario:
        raise PostulacionError("Escribe tu comentario.")
    if len(comentario) > 1000:
        raise PostulacionError("El comentario es muy largo (máximo 1000 caracteres).")
    if calificacion is not None and not 1 <= calificacion <= 5:
        raise PostulacionError("La calificación va de 1 a 5.")

    with transaction.atomic():
        try:
            p = Postulacion.objects.select_for_update().get(pk=postulacion_id, estudiante=estudiante)
        except Postulacion.DoesNotExist:
            raise PostulacionError("No se encontró la postulación.")
        if p.estado != Estado.ACEPTADA:
            raise PostulacionError("Solo puedes comentar un servicio en el que fuiste aceptado.")
        p.comentario = comentario
        p.calificacion = calificacion
        p.fecha_comentario = timezone.now()
        p.save(update_fields=["comentario", "calificacion", "fecha_comentario"])
        return p
