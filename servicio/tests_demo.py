from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from usuarios.models import Usuario

from . import datos_demo as demo
from .matching import vacantes_con_match
from .models import Estudiante, Vacante


def cargar():
    call_command("cargar_datos_demo", stdout=StringIO())


@override_settings(DEBUG=True)
class DatosDemoTests(TestCase):
    def test_crea_estudiantes_con_carrera_y_habilidades(self):
        cargar()
        self.assertEqual(Usuario.objects.filter(rol=Usuario.Rol.ESTUDIANTE).count(), 30)
        for perfil in Estudiante.objects.all():
            self.assertIsNotNone(perfil.carrera)
            self.assertGreaterEqual(perfil.habilidades.count(), 2)

    def test_crea_vacantes_y_una_queda_sin_publicar(self):
        cargar()
        self.assertEqual(Vacante.objects.count(), len(demo.VACANTES))
        self.assertEqual(Vacante.objects.filter(publicada=False).count(), 1)

    def test_se_puede_ejecutar_dos_veces_sin_duplicar(self):
        cargar()
        cargar()
        self.assertEqual(Usuario.objects.filter(rol=Usuario.Rol.ESTUDIANTE).count(), 30)
        self.assertEqual(Vacante.objects.count(), len(demo.VACANTES))

    def test_las_cuentas_demo_pueden_iniciar_sesion(self):
        cargar()
        self.assertTrue(self.client.login(username=demo.ADMIN_DEMO["email"], password=demo.CLAVE_DEMO))
        self.client.logout()
        primero = demo.estudiantes_demo()[0]["email"]
        self.assertTrue(self.client.login(username=primero, password=demo.CLAVE_DEMO))

    def test_los_porcentajes_son_variados(self):
        cargar()
        perfil = Estudiante.objects.get(usuario__email=demo.estudiantes_demo()[0]["email"])
        porcentajes = {r.porcentaje for r in vacantes_con_match(perfil)}
        self.assertGreater(len(porcentajes), 1)

    @override_settings(DEBUG=False)
    def test_no_corre_fuera_de_desarrollo(self):
        with self.assertRaises(CommandError):
            cargar()
