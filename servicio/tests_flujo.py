"""Pruebas de: motivo de rechazo, 'Mi servicio', comentarios y captura del administrador."""

from django.urls import reverse

from .models import Dependencia, Postulacion, Vacante
from .services import PostulacionError, aceptar, comentar, postular, rechazar
from .tests_vistas import VistasBase

Estado = Postulacion.Estado


class MotivoDeRechazoTests(VistasBase):
    def test_sin_motivo_no_rechaza(self):
        p = postular(self.estudiante(1), self.vacante().pk)
        self.entrar_admin()
        r = self.client.post(reverse("rechazar_postulacion", args=[p.pk]), {"nota": "   "}, follow=True)
        self.assertContains(r, "Escribe el motivo del rechazo")
        p.refresh_from_db()
        self.assertEqual(p.estado, Estado.PENDIENTE)

    def test_el_estudiante_ve_el_motivo_en_vacantes_y_en_mi_servicio(self):
        e = self.estudiante(1)
        p = postular(e, self.vacante(titulo="Soporte").pk)
        rechazar(p.pk, "Tu perfil no coincide")
        self.entrar(e)
        self.assertContains(self.client.get(reverse("vacantes")), "Tu perfil no coincide")
        self.assertContains(self.client.get(reverse("mi_servicio")), "Tu perfil no coincide")

    def test_tras_rechazo_puede_postularse_a_otra(self):
        e = self.estudiante(1)
        a, b = self.vacante(titulo="A"), self.vacante(titulo="B")
        rechazar(postular(e, a.pk).pk, "No")
        self.assertEqual(postular(e, b.pk).estado, Estado.PENDIENTE)

    def test_el_panel_tiene_la_ventana_de_motivo(self):
        postular(self.estudiante(1), self.vacante().pk)
        self.entrar_admin()
        r = self.client.get(reverse("panel_admin"))
        self.assertContains(r, "modalRechazo")
        self.assertContains(r, "Motivo del rechazo")


class MiServicioTests(VistasBase):
    def test_sin_postulacion(self):
        e = self.estudiante(1)
        self.entrar(e)
        self.assertContains(self.client.get(reverse("mi_servicio")), "Todavía no tienes una postulación activa")

    def test_pendiente(self):
        e = self.estudiante(1)
        postular(e, self.vacante(titulo="Soporte").pk)
        self.entrar(e)
        self.assertContains(self.client.get(reverse("mi_servicio")), "Pendiente de revisión")

    def test_aceptada_muestra_dependencia_y_responsable(self):
        Dependencia.objects.filter(pk=self.dep.pk).update(
            descripcion="Biblioteca principal del campus", contacto_nombre="Mtro. Ramírez",
            contacto_email="ramirez@uni.mx", contacto_telefono="555-1234",
        )
        e = self.estudiante(1)
        aceptar(postular(e, self.vacante(titulo="Catalogación").pk).pk)
        self.entrar(e)
        r = self.client.get(reverse("mi_servicio"))
        for texto in ("¡Aceptado!", "Catalogación", "Biblioteca principal del campus",
                      "Mtro. Ramírez", "ramirez@uni.mx", "555-1234", "480 horas"):
            self.assertContains(r, texto)

    def test_guarda_comentario_y_calificacion(self):
        e = self.estudiante(1)
        p = postular(e, self.vacante().pk)
        aceptar(p.pk)
        self.entrar(e)
        r = self.client.post(reverse("mi_servicio"), {"comentario": "Aprendí mucho", "calificacion": "4"})
        self.assertRedirects(r, reverse("mi_servicio"))
        p.refresh_from_db()
        self.assertEqual((p.comentario, p.calificacion), ("Aprendí mucho", 4))
        self.assertIsNotNone(p.fecha_comentario)
        self.assertContains(self.client.get(reverse("mi_servicio")), "Aprendí mucho")

    def test_comentario_sin_calificacion(self):
        e = self.estudiante(1)
        p = postular(e, self.vacante().pk)
        aceptar(p.pk)
        self.entrar(e)
        self.client.post(reverse("mi_servicio"), {"comentario": "Bien", "calificacion": ""})
        p.refresh_from_db()
        self.assertEqual(p.comentario, "Bien")
        self.assertIsNone(p.calificacion)

    def test_comentario_vacio_no_se_guarda(self):
        e = self.estudiante(1)
        p = postular(e, self.vacante().pk)
        aceptar(p.pk)
        self.entrar(e)
        r = self.client.post(reverse("mi_servicio"), {"comentario": "  "})
        self.assertEqual(r.status_code, 200)
        p.refresh_from_db()
        self.assertEqual(p.comentario, "")

    def test_el_administrador_no_entra(self):
        self.entrar_admin()
        self.assertEqual(self.client.get(reverse("mi_servicio")).status_code, 403)


class ServicioComentarTests(VistasBase):
    def test_solo_si_fue_aceptada(self):
        e = self.estudiante(1)
        p = postular(e, self.vacante().pk)
        with self.assertRaises(PostulacionError):
            comentar(p.pk, e, "Hola")

    def test_no_comenta_en_la_postulacion_de_otro(self):
        e1, e2 = self.estudiante(1), self.estudiante(2)
        p = postular(e1, self.vacante(cupos=2).pk)
        aceptar(p.pk)
        with self.assertRaises(PostulacionError):
            comentar(p.pk, e2, "Hola")

    def test_valida_calificacion_y_longitud(self):
        e = self.estudiante(1)
        p = postular(e, self.vacante().pk)
        aceptar(p.pk)
        with self.assertRaises(PostulacionError):
            comentar(p.pk, e, "Hola", 9)
        with self.assertRaises(PostulacionError):
            comentar(p.pk, e, "x" * 1001)

    def test_se_puede_corregir(self):
        e = self.estudiante(1)
        p = postular(e, self.vacante().pk)
        aceptar(p.pk)
        comentar(p.pk, e, "Primero", 3)
        comentar(p.pk, e, "Corregido", 5)
        p.refresh_from_db()
        self.assertEqual((p.comentario, p.calificacion), ("Corregido", 5))


class HistorialTests(VistasBase):
    def test_muestra_resueltas_con_motivo_y_comentario(self):
        e1, e2 = self.estudiante(1), self.estudiante(2)
        v = self.vacante(cupos=2)
        p1 = postular(e1, v.pk)
        aceptar(p1.pk)
        comentar(p1.pk, e1, "Excelente experiencia", 5)
        rechazar(postular(e2, v.pk).pk, "Faltan habilidades")
        self.entrar_admin()
        r = self.client.get(reverse("historial"))
        for texto in ("Estudiante 1", "Estudiante 2", "Excelente experiencia", "Faltan habilidades"):
            self.assertContains(r, texto)

    def test_filtra_por_estado_y_no_lista_pendientes(self):
        e1, e2, e3 = self.estudiante(1), self.estudiante(2), self.estudiante(3)
        v = self.vacante(cupos=3)
        aceptar(postular(e1, v.pk).pk)
        rechazar(postular(e2, v.pk).pk, "No")
        postular(e3, v.pk)
        self.entrar_admin()
        r = self.client.get(reverse("historial") + "?estado=aceptada")
        self.assertContains(r, "Estudiante 1")
        self.assertNotContains(r, "Estudiante 2")
        self.assertNotContains(r, "Estudiante 3")

    def test_un_estudiante_no_ve_el_historial(self):
        e = self.estudiante(1)
        self.entrar(e)
        self.assertEqual(self.client.get(reverse("historial")).status_code, 403)


class CapturaDelAdministradorTests(VistasBase):
    def datos_vacante(self, **extra):
        datos = {
            "dependencia": self.dep.pk, "titulo": "Nueva vacante", "descripcion": "Actividades",
            "cupos": 2, "horas": 480, "fecha_inicio": "2027-02-01", "fecha_fin": "2027-08-01",
            "habilidades": [self.python.pk], "porcentaje_minimo": 0, "publicada": "on",
        }
        datos.update(extra)
        return datos

    def test_crea_y_publica_una_vacante(self):
        self.entrar_admin()
        r = self.client.post(reverse("vacante_nueva"), self.datos_vacante())
        self.assertRedirects(r, reverse("admin_vacantes"))
        v = Vacante.objects.get(titulo="Nueva vacante")
        self.assertTrue(v.publicada)
        self.assertEqual(list(v.habilidades.all()), [self.python])

    def test_la_vacante_publicada_aparece_al_estudiante(self):
        self.entrar_admin()
        self.client.post(reverse("vacante_nueva"), self.datos_vacante(titulo="Vista por alumnos"))
        self.client.logout()
        e = self.estudiante(1)
        self.entrar(e)
        self.assertContains(self.client.get(reverse("vacantes")), "Vista por alumnos")

    def test_sin_publicar_no_la_ve_el_estudiante(self):
        self.entrar_admin()
        datos = self.datos_vacante(titulo="Borrador")
        del datos["publicada"]
        self.client.post(reverse("vacante_nueva"), datos)
        self.assertFalse(Vacante.objects.get(titulo="Borrador").publicada)

    def test_fecha_fin_anterior_es_error(self):
        self.entrar_admin()
        r = self.client.post(reverse("vacante_nueva"), self.datos_vacante(fecha_fin="2026-01-01"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "no puede ser anterior")
        self.assertFalse(Vacante.objects.filter(titulo="Nueva vacante").exists())

    def test_edita_una_vacante(self):
        v = self.vacante(titulo="Vieja")
        self.entrar_admin()
        r = self.client.post(reverse("vacante_editar", args=[v.pk]), self.datos_vacante(titulo="Renombrada"))
        self.assertRedirects(r, reverse("admin_vacantes"))
        v.refresh_from_db()
        self.assertEqual(v.titulo, "Renombrada")

    def test_no_se_bajan_los_cupos_por_debajo_de_los_aceptados(self):
        e1, e2 = self.estudiante(1), self.estudiante(2)
        v = self.vacante(cupos=2)
        aceptar(postular(e1, v.pk).pk)
        aceptar(postular(e2, v.pk).pk)
        self.entrar_admin()
        r = self.client.post(reverse("vacante_editar", args=[v.pk]), self.datos_vacante(cupos=1))
        self.assertContains(r, "estudiantes aceptados")
        v.refresh_from_db()
        self.assertEqual(v.cupos, 2)

    def test_publicar_y_ocultar(self):
        v = self.vacante(publicada=False)
        self.entrar_admin()
        self.client.post(reverse("vacante_publicar", args=[v.pk]))
        v.refresh_from_db()
        self.assertTrue(v.publicada)
        self.client.post(reverse("vacante_publicar", args=[v.pk]))
        v.refresh_from_db()
        self.assertFalse(v.publicada)

    def test_publicar_exige_post(self):
        v = self.vacante()
        self.entrar_admin()
        self.assertEqual(self.client.get(reverse("vacante_publicar", args=[v.pk])).status_code, 405)

    def test_lista_de_vacantes_con_cupos(self):
        self.vacante(titulo="Con cupos", cupos=3)
        self.entrar_admin()
        r = self.client.get(reverse("admin_vacantes"))
        self.assertContains(r, "Con cupos")
        self.assertContains(r, "0 / 3")

    def test_crea_y_edita_dependencia_con_responsable(self):
        self.entrar_admin()
        r = self.client.post(reverse("dependencia_nueva"), {
            "nombre": "Casa de la Cultura", "descripcion": "Talleres", "contacto_nombre": "Lic. Pérez",
            "contacto_email": "perez@uni.mx", "contacto_telefono": "555", "activa": "on",
        })
        self.assertRedirects(r, reverse("admin_dependencias"))
        d = Dependencia.objects.get(nombre="Casa de la Cultura")
        self.assertEqual(d.contacto_nombre, "Lic. Pérez")
        self.client.post(reverse("dependencia_editar", args=[d.pk]), {
            "nombre": "Casa de la Cultura", "contacto_nombre": "Dra. Soto", "activa": "on",
        })
        d.refresh_from_db()
        self.assertEqual(d.contacto_nombre, "Dra. Soto")

    def test_nombre_de_dependencia_repetido_es_error(self):
        self.entrar_admin()
        r = self.client.post(reverse("dependencia_nueva"), {"nombre": "Biblioteca", "activa": "on"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Dependencia.objects.filter(nombre="Biblioteca").count(), 1)

    def test_un_estudiante_no_puede_capturar(self):
        e = self.estudiante(1)
        self.entrar(e)
        for nombre in ("admin_vacantes", "vacante_nueva", "admin_dependencias", "dependencia_nueva"):
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 403, nombre)
        self.assertEqual(self.client.post(reverse("vacante_nueva"), self.datos_vacante()).status_code, 403)
        self.assertFalse(Vacante.objects.filter(titulo="Nueva vacante").exists())


class MenuTests(VistasBase):
    def test_el_estudiante_tiene_cambiar_contrasena_y_mi_servicio(self):
        e = self.estudiante(1)
        self.entrar(e)
        r = self.client.get(reverse("vacantes"))
        self.assertContains(r, reverse("cambiar_password"))
        self.assertContains(r, reverse("mi_servicio"))

    def test_el_administrador_ve_su_menu(self):
        self.entrar_admin()
        r = self.client.get(reverse("panel_admin"))
        for nombre in ("historial", "admin_vacantes", "admin_dependencias", "cambiar_password"):
            self.assertContains(r, reverse(nombre))
