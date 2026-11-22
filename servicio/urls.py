from django.urls import path

from . import views

urlpatterns = [
    # Estudiante
    path("vacantes/", views.vacantes, name="vacantes"),
    path("vacantes/<int:vacante_id>/postular/", views.postularme, name="postular"),
    path("postulaciones/<int:postulacion_id>/cancelar/", views.cancelar_postulacion, name="cancelar_postulacion"),
    path("perfil/", views.perfil, name="perfil"),
    path("mi-servicio/", views.mi_servicio, name="mi_servicio"),
    # Administrador
    path("panel/admin/", views.panel_admin, name="panel_admin"),
    path("panel/admin/postulaciones/<int:postulacion_id>/aceptar/", views.aceptar_postulacion, name="aceptar_postulacion"),
    path("panel/admin/postulaciones/<int:postulacion_id>/rechazar/", views.rechazar_postulacion, name="rechazar_postulacion"),
    path("panel/admin/historial/", views.historial, name="historial"),
    path("panel/admin/postulaciones/<int:postulacion_id>/comentario/", views.comentario_visibilidad, name="comentario_visibilidad"),
    path("panel/admin/vacantes/", views.admin_vacantes, name="admin_vacantes"),
    path("panel/admin/vacantes/nueva/", views.vacante_nueva, name="vacante_nueva"),
    path("panel/admin/vacantes/<int:vacante_id>/editar/", views.vacante_editar, name="vacante_editar"),
    path("panel/admin/vacantes/<int:vacante_id>/publicar/", views.vacante_publicar, name="vacante_publicar"),
    path("panel/admin/dependencias/", views.admin_dependencias, name="admin_dependencias"),
    path("panel/admin/dependencias/nueva/", views.dependencia_nueva, name="dependencia_nueva"),
    path("panel/admin/dependencias/<int:dependencia_id>/editar/", views.dependencia_editar, name="dependencia_editar"),
]
