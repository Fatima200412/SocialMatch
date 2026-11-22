import csv
import os
import tempfile
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Usuario

CLAVE = "Clave-segura-123"
NUEVA = "Otra-clave-segura-456"


def crear(email, rol=Usuario.Rol.ESTUDIANTE, cambiar=False):
    return Usuario.objects.create_user(
        email=email, password=CLAVE, nombre="Persona", rol=rol, debe_cambiar_password=cambiar
    )


class LoginTests(TestCase):
    def setUp(self):
        self.estudiante = crear("ana@uni.mx")
        self.admin = crear("admin@uni.mx", rol=Usuario.Rol.ADMIN)

    def entrar(self, correo, clave=CLAVE, extra=""):
        return self.client.post(
            reverse("login") + extra, {"username": correo, "password": clave}
        )

    def test_estudiante_va_a_sus_vacantes(self):
        r = self.entrar("Ana@Uni.mx")  # mayúsculas no importan
        self.assertRedirects(r, reverse("vacantes"), fetch_redirect_response=False)

    def test_admin_va_a_su_panel(self):
        r = self.entrar("admin@uni.mx")
        self.assertRedirects(r, reverse("panel_admin"), fetch_redirect_response=False)

    def test_respeta_next(self):
        r = self.entrar("ana@uni.mx", extra="?next=" + reverse("perfil"))
        self.assertRedirects(r, reverse("perfil"), fetch_redirect_response=False)

    def test_clave_incorrecta_no_entra(self):
        r = self.entrar("ana@uni.mx", clave="otra")
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_ya_no_existe_registro(self):
        self.assertEqual(self.client.get("/registro/").status_code, 404)

    def test_logout_cierra_sesion(self):
        self.client.login(username="ana@uni.mx", password=CLAVE)
        self.client.post(reverse("logout"))
        self.assertNotIn("_auth_user_id", self.client.session)


class AccesoPorRolTests(TestCase):
    def setUp(self):
        crear("ana@uni.mx")
        crear("admin@uni.mx", rol=Usuario.Rol.ADMIN)

    def test_sin_sesion_pide_login(self):
        r = self.client.get(reverse("panel_admin"))
        self.assertRedirects(
            r, f"{reverse('login')}?next={reverse('panel_admin')}", fetch_redirect_response=False
        )

    def test_estudiante_no_ve_panel_admin(self):
        self.client.login(username="ana@uni.mx", password=CLAVE)
        self.assertEqual(self.client.get(reverse("panel_admin")).status_code, 403)

    def test_admin_no_ve_las_vacantes(self):
        self.client.login(username="admin@uni.mx", password=CLAVE)
        self.assertEqual(self.client.get(reverse("vacantes")).status_code, 403)

    def test_cada_rol_ve_su_panel(self):
        self.client.login(username="ana@uni.mx", password=CLAVE)
        self.assertEqual(self.client.get(reverse("vacantes")).status_code, 200)
        self.client.logout()
        self.client.login(username="admin@uni.mx", password=CLAVE)
        self.assertEqual(self.client.get(reverse("panel_admin")).status_code, 200)

    def test_mi_panel_redirige_segun_rol(self):
        self.client.login(username="admin@uni.mx", password=CLAVE)
        r = self.client.get(reverse("mi_panel"))
        self.assertRedirects(r, reverse("panel_admin"), fetch_redirect_response=False)

    def test_mi_panel_manda_al_estudiante_a_sus_vacantes(self):
        self.client.login(username="ana@uni.mx", password=CLAVE)
        r = self.client.get(reverse("mi_panel"))
        self.assertRedirects(r, reverse("vacantes"), fetch_redirect_response=False)


class ClaveTemporalTests(TestCase):
    def test_obliga_a_cambiar_la_clave_antes_de_usar_el_sitio(self):
        usuario = crear("nuevo@uni.mx", cambiar=True)
        self.client.login(username="nuevo@uni.mx", password=CLAVE)

        r = self.client.get(reverse("vacantes"))
        self.assertRedirects(r, reverse("cambiar_password"), fetch_redirect_response=False)

        r = self.client.post(
            reverse("cambiar_password"),
            {"old_password": CLAVE, "new_password1": NUEVA, "new_password2": NUEVA},
        )
        self.assertRedirects(r, reverse("mi_panel"), fetch_redirect_response=False)

        usuario.refresh_from_db()
        self.assertFalse(usuario.debe_cambiar_password)
        self.assertTrue(usuario.check_password(NUEVA))
        self.assertEqual(self.client.get(reverse("vacantes")).status_code, 200)


class ImportarEstudiantesTests(TestCase):
    def importar(self, contenido, *extra):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "estudiantes.csv")
            salida = os.path.join(carpeta, "credenciales.csv")
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(contenido)
            call_command("importar_estudiantes", ruta, "--salida", salida, *extra, stdout=StringIO())
            filas = []
            if os.path.exists(salida):
                with open(salida, newline="", encoding="utf-8-sig") as f:
                    filas = list(csv.DictReader(f))
            return filas

    def test_crea_cuentas_con_clave_temporal_que_funciona(self):
        filas = self.importar("nombre,email\nAna Pérez,Ana@uni.mx\nLuis Gómez,luis@uni.mx\n")
        self.assertEqual(Usuario.objects.count(), 2)
        ana = Usuario.objects.get(email="ana@uni.mx")
        self.assertEqual(ana.rol, Usuario.Rol.ESTUDIANTE)
        self.assertTrue(ana.debe_cambiar_password)
        clave = next(f["contraseña_temporal"] for f in filas if f["email"] == "ana@uni.mx")
        self.assertTrue(ana.check_password(clave))

    def test_acepta_punto_y_coma_de_excel(self):
        self.importar("nombre;email\nAna;ana@uni.mx\n")
        self.assertTrue(Usuario.objects.filter(email="ana@uni.mx").exists())

    def test_omite_repetidos_y_filas_invalidas(self):
        crear("ana@uni.mx")
        self.importar("nombre,email\nAna,ana@uni.mx\nMala,no-es-correo\n,sin@uni.mx\nBien,bien@uni.mx\n")
        self.assertEqual(Usuario.objects.count(), 2)  # ana (ya existía) + bien

    def test_filtra_por_dominio(self):
        self.importar("nombre,email\nA,a@uni.mx\nB,b@gmail.com\n", "--dominio", "uni.mx")
        self.assertTrue(Usuario.objects.filter(email="a@uni.mx").exists())
        self.assertFalse(Usuario.objects.filter(email="b@gmail.com").exists())
