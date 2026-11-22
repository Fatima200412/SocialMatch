from django.urls import reverse

from usuarios.models import Usuario

from .models import Carrera, Postulacion
from .services import aceptar, postular
from .tests import Base

CLAVE = "Clave-segura-123"
Estado = Postulacion.Estado


class VistasBase(Base):
    def entrar(self, perfil):
        self.assertTrue(self.client.login(username=perfil.usuario.email, password=CLAVE))

    def entrar_admin(self):
        Usuario.objects.create_user(
            email="admin@uni.mx", password=CLAVE, nombre="Admin Uno",
            rol=Usuario.Rol.ADMIN, debe_cambiar_password=False,
        )
        self.assertTrue(self.client.login(username="admin@uni.mx", password=CLAVE))


class VacantesVistaTests(VistasBase):
    def test_muestra_tarjeta_con_porcentaje_y_boton(self):
        e = self.estudiante(1, [self.python])
        self.vacante(titulo="Soporte a laboratorios", habilidades=[self.python, self.js])
        self.entrar(e)
        r = self.client.get(reverse("vacantes"))
        self.assertContains(r, "Soporte a laboratorios")
        self.assertContains(r, "50 %")
        self.assertContains(r, "Postularme")
        self.assertContains(r, "Biblioteca")  # la dependencia

    def test_no_muestra_vacantes_sin_publicar(self):
        e = self.estudiante(1)
        self.vacante(titulo="Oculta", publicada=False)
        self.entrar(e)
        self.assertNotContains(self.client.get(reverse("vacantes")), "Oculta")

    def test_sin_habilidades_muestra_aviso_de_completar_perfil(self):
        e = self.estudiante(1)
        self.vacante()
        self.entrar(e)
        self.assertContains(self.client.get(reverse("vacantes")), "Completa tu perfil")

    def test_postularme_crea_la_postulacion(self):
        e = self.estudiante(1)
        v = self.vacante()
        self.entrar(e)
        r = self.client.post(reverse("postular", args=[v.pk]))
        self.assertRedirects(r, reverse("vacantes"))
        self.assertEqual(Postulacion.objects.filter(estudiante=e, vacante=v, estado=Estado.PENDIENTE).count(), 1)
        self.assertContains(self.client.get(reverse("vacantes")), "Tu postulación")

    def test_segunda_postulacion_muestra_el_error(self):
        e = self.estudiante(1)
        a, b = self.vacante(titulo="A", cupos=2), self.vacante(titulo="B", cupos=2)
        self.entrar(e)
        self.client.post(reverse("postular", args=[a.pk]))
        r = self.client.post(reverse("postular", args=[b.pk]), follow=True)
        self.assertContains(r, "Ya tienes una postulación activa")
        self.assertEqual(Postulacion.objects.filter(estudiante=e).count(), 1)

    def test_vacante_llena_ya_no_ofrece_postularme(self):
        e1, e2 = self.estudiante(1), self.estudiante(2)
        v = self.vacante(cupos=1)
        aceptar(postular(e1, v.pk).pk)
        self.entrar(e2)
        r = self.client.get(reverse("vacantes"))
        self.assertNotContains(r, "Postularme")
        self.assertContains(r, "Sin cupos")

    def test_no_se_puede_postular_con_get(self):
        e = self.estudiante(1)
        v = self.vacante()
        self.entrar(e)
        self.assertEqual(self.client.get(reverse("postular", args=[v.pk])).status_code, 405)

    def test_cancelar_postulacion(self):
        e = self.estudiante(1)
        p = postular(e, self.vacante().pk)
        self.entrar(e)
        self.client.post(reverse("cancelar_postulacion", args=[p.pk]))
        p.refresh_from_db()
        self.assertEqual(p.estado, Estado.CANCELADA)

    def test_nadie_cancela_la_postulacion_de_otro(self):
        e1, e2 = self.estudiante(1), self.estudiante(2)
        p = postular(e1, self.vacante(cupos=2).pk)
        self.entrar(e2)
        self.client.post(reverse("cancelar_postulacion", args=[p.pk]))
        p.refresh_from_db()
        self.assertEqual(p.estado, Estado.PENDIENTE)

    def test_el_administrador_no_ve_las_vacantes_del_estudiante(self):
        self.entrar_admin()
        self.assertEqual(self.client.get(reverse("vacantes")).status_code, 403)


class PerfilVistaTests(VistasBase):
    def test_se_ve_el_formulario(self):
        e = self.estudiante(1)
        Carrera.objects.create(nombre="Ingeniería en Sistemas")
        self.entrar(e)
        r = self.client.get(reverse("perfil"))
        self.assertContains(r, "Ingeniería en Sistemas")
        self.assertContains(r, "Python")

    def test_guarda_carrera_y_habilidades(self):
        e = self.estudiante(1)
        carrera = Carrera.objects.create(nombre="Contaduría")
        self.entrar(e)
        r = self.client.post(
            reverse("perfil"),
            {"carrera": carrera.pk, "habilidades": [self.python.pk, self.sql.pk]},
        )
        self.assertRedirects(r, reverse("vacantes"))
        e.refresh_from_db()
        self.assertEqual(e.carrera, carrera)
        self.assertEqual(set(e.habilidades.all()), {self.python, self.sql})

    def test_la_carrera_es_obligatoria(self):
        e = self.estudiante(1)
        self.entrar(e)
        r = self.client.post(reverse("perfil"), {"habilidades": [self.python.pk]})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(e.habilidades.count(), 0)

    def test_el_administrador_no_tiene_perfil_de_estudiante(self):
        self.entrar_admin()
        self.assertEqual(self.client.get(reverse("perfil")).status_code, 403)


class PanelAdminVistaTests(VistasBase):
    def test_lista_las_pendientes_con_sus_botones(self):
        e = self.estudiante(1, [self.python])
        postular(e, self.vacante(titulo="Soporte", habilidades=[self.python, self.js]).pk)
        self.entrar_admin()
        r = self.client.get(reverse("panel_admin"))
        self.assertContains(r, "Estudiante 1")
        self.assertContains(r, "Soporte")
        self.assertContains(r, "50 %")
        self.assertContains(r, "Aceptar")
        self.assertContains(r, "Rechazar")

    def test_sin_pendientes(self):
        self.entrar_admin()
        self.assertContains(self.client.get(reverse("panel_admin")), "No hay postulaciones pendientes")

    def test_no_lista_las_ya_resueltas(self):
        e = self.estudiante(1)
        aceptar(postular(e, self.vacante().pk).pk)
        self.entrar_admin()
        self.assertNotContains(self.client.get(reverse("panel_admin")), "Estudiante 1")

    def test_aceptar(self):
        e = self.estudiante(1)
        p = postular(e, self.vacante().pk)
        self.entrar_admin()
        r = self.client.post(reverse("aceptar_postulacion", args=[p.pk]))
        self.assertRedirects(r, reverse("panel_admin"))
        p.refresh_from_db()
        self.assertEqual(p.estado, Estado.ACEPTADA)

    def test_rechazar(self):
        e = self.estudiante(1)
        p = postular(e, self.vacante().pk)
        self.entrar_admin()
        self.client.post(reverse("rechazar_postulacion", args=[p.pk]), {"nota": "No cumple el perfil"})
        p.refresh_from_db()
        self.assertEqual(p.estado, Estado.RECHAZADA)
        self.assertEqual(p.nota, "No cumple el perfil")

    def test_resolver_dos_veces_muestra_error(self):
        e = self.estudiante(1)
        p = postular(e, self.vacante().pk)
        self.entrar_admin()
        self.client.post(reverse("aceptar_postulacion", args=[p.pk]))
        r = self.client.post(reverse("aceptar_postulacion", args=[p.pk]), follow=True)
        self.assertContains(r, "ya fue resuelta")

    def test_un_estudiante_no_puede_aceptar(self):
        e = self.estudiante(1)
        p = postular(e, self.vacante().pk)
        self.entrar(e)
        r = self.client.post(reverse("aceptar_postulacion", args=[p.pk]))
        self.assertEqual(r.status_code, 403)
        p.refresh_from_db()
        self.assertEqual(p.estado, Estado.PENDIENTE)

    def test_un_estudiante_no_ve_el_panel(self):
        e = self.estudiante(1)
        self.entrar(e)
        self.assertEqual(self.client.get(reverse("panel_admin")).status_code, 403)

    def test_aceptar_no_funciona_con_get(self):
        e = self.estudiante(1)
        p = postular(e, self.vacante().pk)
        self.entrar_admin()
        self.assertEqual(self.client.get(reverse("aceptar_postulacion", args=[p.pk])).status_code, 405)
