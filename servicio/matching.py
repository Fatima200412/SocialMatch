"""Compatibilidad entre un estudiante y una vacante.

Cálculo (simple y explicable): de las habilidades que pide la vacante, ¿qué
porcentaje tiene el estudiante?  Ej.: la vacante pide Python, SQL y Excel y el
alumno tiene Python y Excel → 2 de 3 = 67 %.

Una vacante que no pide habilidades es compatible con todos (100 %).
"""
from collections import namedtuple

from django.db.models import Count, Q

from .models import Postulacion, Vacante

ResultadoVacante = namedtuple(
    "ResultadoVacante", "vacante porcentaje cupos_disponibles cumple_minimo"
)


def calcular_porcentaje(habilidades_estudiante, habilidades_vacante):
    """Recibe dos colecciones de ids (o de cualquier valor comparable)."""
    requeridas = set(habilidades_vacante)
    if not requeridas:
        return 100
    return round(100 * len(requeridas & set(habilidades_estudiante)) / len(requeridas))


def vacantes_con_match(estudiante):
    """Vacantes publicadas con su porcentaje para este estudiante, de mayor a menor.

    Usa pocas consultas (no una por vacante): cuenta los lugares ocupados con
    una anotación y trae las habilidades de todas las vacantes de una vez.
    """
    del_estudiante = set(estudiante.habilidades.values_list("id", flat=True))

    vacantes = (
        Vacante.objects.filter(publicada=True)
        .select_related("dependencia")
        .prefetch_related("habilidades")
        .annotate(
            ocupados=Count(
                "postulaciones", filter=Q(postulaciones__estado=Postulacion.Estado.ACEPTADA)
            )
        )
    )

    resultados = []
    for v in vacantes:
        porcentaje = calcular_porcentaje(del_estudiante, [h.id for h in v.habilidades.all()])
        resultados.append(
            ResultadoVacante(
                vacante=v,
                porcentaje=porcentaje,
                cupos_disponibles=max(v.cupos - v.ocupados, 0),
                cumple_minimo=porcentaje >= v.porcentaje_minimo,
            )
        )
    resultados.sort(key=lambda r: r.porcentaje, reverse=True)
    return resultados
