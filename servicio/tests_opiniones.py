"""Los comentarios de quienes ya hicieron el servicio se muestran a quienes van a postularse."""
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from .models import Carrera, Dependencia, Postulacion
from .services import aceptar, comentar, postular
from .tests_vistas import VistasBase

Estado = Postulacion.Estado


class OpinionesVisiblesTests(VistasBase):
    def alumno_con_comentario(self, n, texto, calificacion=None, vacante=None, carrera=None):
        e = self.estudiante(n)
        if carrera:
            e.carrera = carrera
            e.save()
        p = postular(e, (vacante or self.vacante(titulo=f"Vacante {n}")).pk)
        aceptar(p.pk)
        comentar(p.pk, e, texto, calificacion)
        return e, p

    def test_otro_estudiante_ve_el_comentario_antes_de_postularse(self):
        carrera = Carrera.objects.create(nombre="Contaduría")
        v = self.vacante(titulo="Catalogación", cupos=2)
        self.alumno_con_comentario(1, "Muy buen ambiente de trabajo", 5, vacante=v, carrera=carrera)
        self.entrar(self.estudiante(2))
        r = self.client.get(reverse("vacantes"))
        self.assertContains(r, "Muy buen ambiente de trabajo")
        self.assertContains(r, "Estudiante de Contaduría")
        self.assertRegex(r.content.decode(), r"★ 5[.,]0")  # con idioma "es" el decimal es coma

    def test_es_anonimo_no_sale_el_nombre(self):
        v = self.vacante(cupos=2)
        self.alumno_con_comentario(1, "Aprendí mucho", vacante=v)
        self.entrar(self.estudiante(2))
        r = self.client.get(reverse("vacantes"))
        self.assertContains(r, "Aprendí mucho")
        self.assertNotContains(r, "Estudiante 1")
        self.assertNotContains(r, "e1@uni.mx")

    def test_el_comentario_solo_sale_en_su_propia_vacante(self):
        """Dos vacantes de la misma dependencia: el comentario no se copia a la otra."""
        con = self.vacante(titulo="Con comentario", cupos=2)
        sin = self.vacante(titulo="Sin comentario", cupos=2)
        self.alumno_con_comentario(1, "Solo para la primera", vacante=con)
        self.entrar(self.estudiante(2))
        r = self.client.get(reverse("vacantes"))
        self.assertEqual(r.content.decode().count("Solo para la primera"), 1)
        self.assertContains(r, f'id="opiniones-{con.pk}"')
        self.assertNotContains(r, f'id="opiniones-{sin.pk}"')

    def test_promedio_y_total(self):
        v = self.vacante(titulo="Con varios", cupos=3)
        self.alumno_con_comentario(1, "Bien", 4, vacante=v)
        self.alumno_con_comentario(2, "Excelente", 5, vacante=v)
        self.entrar(self.estudiante(3))
        r = self.client.get(reverse("vacantes"))
        self.assertRegex(r.content.decode(), r"★ 4[.,]5")
        self.assertContains(r, "2 comentarios de estudiantes")

    def test_singular(self):
        v = self.vacante(cupos=2)
        self.alumno_con_comentario(1, "Bien", 4, vacante=v)
        self.entrar(self.estudiante(2))
        self.assertContains(self.client.get(reverse("vacantes")), "1 comentario de estudiantes")

    def test_sin_calificacion_no_muestra_promedio(self):
        v = self.vacante(cupos=2)
        self.alumno_con_comentario(1, "Sin nota", vacante=v)
        self.entrar(self.estudiante(2))
        r = self.client.get(reverse("vacantes"))
        self.assertContains(r, "Sin nota")
        self.assertNotContains(r, "★ ")

    def test_la_ventana_muestra_hasta_10_comentarios_recientes(self):
        v = self.vacante(titulo="Popular", cupos=12)
        for n in range(1, 12):
            self.alumno_con_comentario(n, f"Opinión {n:02d} de prueba", 5, vacante=v)
        self.entrar(self.estudiante(99))
        r = self.client.get(reverse("vacantes"))
        self.assertContains(r, "11 comentarios de estudiantes")
        self.assertNotContains(r, "Opinión 01 de prueba")
        self.assertContains(r, "Opinión 11 de prueba")

    def test_sin_comentarios_no_aparece_la_seccion(self):
        self.vacante()
        self.entrar(self.estudiante(1))
        self.assertNotContains(self.client.get(reverse("vacantes")), "de estudiantes")

    def test_una_postulacion_no_aceptada_no_cuenta(self):
        e = self.estudiante(1)
        p = postular(e, self.vacante().pk)
        Postulacion.objects.filter(pk=p.pk).update(comentario="No debería verse")
        self.entrar(self.estudiante(2))
        self.assertNotContains(self.client.get(reverse("vacantes")), "No debería verse")

    def test_usa_las_consultas_justas(self):
        """Los comentarios se traen en una sola consulta, sin importar cuántas vacantes haya."""
        for n in range(1, 4):
            self.alumno_con_comentario(n, f"Comentario {n}", 4, vacante=self.vacante(titulo=f"V{n}"))
        self.entrar(self.estudiante(50))
        self.client.get(reverse("vacantes"))  # calienta la sesión
        with CaptureQueriesContext(connection) as pocas:
            self.client.get(reverse("vacantes"))
        for n in range(4, 8):
            self.alumno_con_comentario(n, f"Comentario {n}", 4, vacante=self.vacante(titulo=f"V{n}"))
        with CaptureQueriesContext(connection) as muchas:
            self.client.get(reverse("vacantes"))
        self.assertEqual(len(pocas), len(muchas))


class ModeracionTests(VistasBase):
    def preparar(self):
        e = self.estudiante(1)
        p = postular(e, self.vacante().pk)
        aceptar(p.pk)
        comentar(p.pk, e, "Comentario polémico", 2)
        return p

    def test_el_administrador_oculta_y_los_estudiantes_ya_no_lo_ven(self):
        p = self.preparar()
        self.entrar_admin()
        r = self.client.post(reverse("comentario_visibilidad", args=[p.pk]), follow=True)
        self.assertContains(r, "ya no lo ven los estudiantes")
        p.refresh_from_db()
        self.assertTrue(p.comentario_oculto)
        self.assertContains(r, "Comentario polémico")  # el admin sigue viéndolo en el historial
        self.assertContains(r, "Oculto a estudiantes")
        self.client.logout()
        self.entrar(self.estudiante(2))
        self.assertNotContains(self.client.get(reverse("vacantes")), "Comentario polémico")

    def test_se_puede_volver_a_mostrar(self):
        p = self.preparar()
        self.entrar_admin()
        self.client.post(reverse("comentario_visibilidad", args=[p.pk]))
        self.client.post(reverse("comentario_visibilidad", args=[p.pk]))
        p.refresh_from_db()
        self.assertFalse(p.comentario_oculto)

    def test_un_estudiante_no_puede_ocultar(self):
        p = self.preparar()
        self.entrar(self.estudiante(2))
        self.assertEqual(self.client.post(reverse("comentario_visibilidad", args=[p.pk])).status_code, 403)
        p.refresh_from_db()
        self.assertFalse(p.comentario_oculto)

    def test_exige_post(self):
        p = self.preparar()
        self.entrar_admin()
        self.assertEqual(self.client.get(reverse("comentario_visibilidad", args=[p.pk])).status_code, 405)

    def test_sin_comentario_da_error(self):
        e = self.estudiante(1)
        p = postular(e, self.vacante().pk)
        aceptar(p.pk)
        self.entrar_admin()
        r = self.client.post(reverse("comentario_visibilidad", args=[p.pk]), follow=True)
        self.assertContains(r, "no tiene comentario")

    def test_el_aviso_de_privacidad_esta_en_mi_servicio(self):
        e = self.estudiante(1)
        aceptar(postular(e, self.vacante().pk).pk)
        self.entrar(e)
        self.assertContains(self.client.get(reverse("mi_servicio")), "de forma anónima")
