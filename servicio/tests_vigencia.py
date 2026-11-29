"""QA-VAC-05: no se postula a vacantes cuyo periodo ya terminó, y se muestran las fechas."""
from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from .models import Postulacion, Vacante
from .services import PostulacionError, aceptar, postular
from .tests_vistas import VistasBase

Estado = Postulacion.Estado


class VigenciaTests(VistasBase):
    def vacante_con_fin(self, dias_desde_hoy, **extra):
        """Vacante cuyo periodo termina hoy + N días (N negativo = ya terminó)."""
        v = self.vacante(**extra)
        hoy = timezone.localdate()
        Vacante.objects.filter(pk=v.pk).update(
            fecha_inicio=hoy - timedelta(days=200), fecha_fin=hoy + timedelta(days=dias_desde_hoy)
        )
        v.refresh_from_db()
        return v

    # ---- backend
    def test_no_se_puede_postular_a_una_vacante_finalizada(self):
        e = self.estudiante(1)
        v = self.vacante_con_fin(-1)
        with self.assertRaisesMessage(PostulacionError, "ya terminó"):
            postular(e, v.pk)
        self.assertEqual(Postulacion.objects.count(), 0)

    def test_el_ultimo_dia_todavia_es_vigente(self):
        e = self.estudiante(1)
        v = self.vacante_con_fin(0)
        self.assertFalse(v.finalizada)
        self.assertEqual(postular(e, v.pk).estado, Estado.PENDIENTE)

    def test_una_vacante_futura_es_vigente(self):
        v = self.vacante_con_fin(30)
        self.assertFalse(v.finalizada)

    def test_finalizada_es_verdadero_un_dia_despues(self):
        self.assertTrue(self.vacante_con_fin(-1).finalizada)

    # ---- vistas
    def test_el_boton_post_directo_tampoco_crea_la_postulacion(self):
        e = self.estudiante(1)
        v = self.vacante_con_fin(-5)
        self.entrar(e)
        r = self.client.post(reverse("postular", args=[v.pk]), follow=True)
        self.assertContains(r, "ya terminó")
        self.assertEqual(Postulacion.objects.filter(estudiante=e).count(), 0)

    def test_la_vacante_finalizada_no_sale_en_el_catalogo(self):
        self.vacante_con_fin(-1, titulo="Ya terminó")
        self.vacante_con_fin(30, titulo="Vigente")
        self.entrar(self.estudiante(1))
        r = self.client.get(reverse("vacantes"))
        self.assertNotContains(r, "Ya terminó")
        self.assertContains(r, "Vigente")

    def test_se_muestran_las_fechas_de_inicio_y_termino(self):
        v = self.vacante(titulo="Con fechas")
        self.entrar(self.estudiante(1))
        esperado = f"Del {v.fecha_inicio:%d/%m/%Y} al {v.fecha_fin:%d/%m/%Y}"
        self.assertContains(self.client.get(reverse("vacantes")), esperado)

    def test_su_propia_vacante_sigue_visible_aunque_ya_termino(self):
        e = self.estudiante(1)
        v = self.vacante_con_fin(30, titulo="Mi servicio")
        aceptar(postular(e, v.pk).pk)
        hoy = timezone.localdate()
        Vacante.objects.filter(pk=v.pk).update(fecha_fin=hoy - timedelta(days=1))
        self.entrar(e)
        r = self.client.get(reverse("vacantes"))
        self.assertContains(r, "Mi servicio")
        self.assertContains(r, "Periodo finalizado")
        self.assertContains(r, "Tu postulación")

    def test_el_admin_ve_cuales_vacantes_finalizaron(self):
        self.vacante_con_fin(-1, titulo="Vieja")
        self.vacante_con_fin(30, titulo="Nueva")
        self.entrar_admin()
        r = self.client.get(reverse("admin_vacantes"))
        self.assertContains(r, "Vieja")
        self.assertContains(r, "Finalizada")
        self.assertEqual(r.content.decode().count("Finalizada"), 1)


class EdicionDeFechasTests(VistasBase):
    """Poner una fecha de fin pasada sin mover la de inicio no se guarda, y el formulario lo dice claro."""

    def datos(self, vacante, inicio, fin):
        return {
            "dependencia": vacante.dependencia_id, "titulo": vacante.titulo, "descripcion": "Actividades",
            "cupos": vacante.cupos, "horas": vacante.horas, "fecha_inicio": inicio, "fecha_fin": fin,
            "porcentaje_minimo": 0, "publicada": "on",
        }

    def test_fin_antes_del_inicio_no_se_guarda_y_avisa(self):
        hoy = timezone.localdate()
        v = self.vacante()
        Vacante.objects.filter(pk=v.pk).update(fecha_inicio=hoy + timedelta(days=30), fecha_fin=hoy + timedelta(days=210))
        self.entrar_admin()
        ayer = (hoy - timedelta(days=1)).isoformat()
        r = self.client.post(reverse("vacante_editar", args=[v.pk]), self.datos(v, (hoy + timedelta(days=30)).isoformat(), ayer))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "No se guardó nada")
        self.assertContains(r, "cambia también la fecha de inicio")
        v.refresh_from_db()
        self.assertEqual(v.fecha_fin, hoy + timedelta(days=210))  # sigue igual

    def test_moviendo_inicio_y_fin_al_pasado_queda_finalizada(self):
        hoy = timezone.localdate()
        v = self.vacante()
        self.entrar_admin()
        r = self.client.post(
            reverse("vacante_editar", args=[v.pk]),
            self.datos(v, (hoy - timedelta(days=30)).isoformat(), (hoy - timedelta(days=1)).isoformat()),
        )
        self.assertRedirects(r, reverse("admin_vacantes"))
        v.refresh_from_db()
        self.assertTrue(v.finalizada)
