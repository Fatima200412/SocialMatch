import os
import tempfile
from datetime import date, timedelta
from io import StringIO

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase
from django.test.utils import CaptureQueriesContext
from django.db import connection

from usuarios.models import Usuario

from .matching import calcular_porcentaje, vacantes_con_match
from .models import Dependencia, Estudiante, Habilidad, Postulacion, Vacante
from .services import PostulacionError, aceptar, cancelar, postular, rechazar

Estado = Postulacion.Estado


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.dep = Dependencia.objects.create(nombre="Biblioteca")
        cls.python = Habilidad.objects.create(nombre="Python")
        cls.js = Habilidad.objects.create(nombre="JavaScript")
        cls.sql = Habilidad.objects.create(nombre="SQL")

    def estudiante(self, n, habilidades=()):
        usuario = Usuario.objects.create_user(
            email=f"e{n}@uni.mx", password="Clave-segura-123", nombre=f"Estudiante {n}",
            debe_cambiar_password=False,
        )
        perfil = Estudiante.de(usuario)
        perfil.habilidades.set(habilidades)
        return perfil

    def vacante(self, cupos=1, habilidades=(), publicada=True, minimo=0, titulo="Apoyo"):
        v = Vacante.objects.create(
            dependencia=self.dep, titulo=titulo, descripcion="Actividades", cupos=cupos,
            fecha_inicio=date.today() + timedelta(days=30), fecha_fin=date.today() + timedelta(days=210),
            porcentaje_minimo=minimo, publicada=publicada,
        )
        v.habilidades.set(habilidades)
        return v


class CalculoDePorcentajeTests(SimpleTestCase):
    def test_vacante_sin_habilidades_es_100(self):
        self.assertEqual(calcular_porcentaje([1], []), 100)
        self.assertEqual(calcular_porcentaje([], []), 100)

    def test_tiene_todas(self):
        self.assertEqual(calcular_porcentaje([1, 2], [1, 2]), 100)

    def test_no_tiene_ninguna(self):
        self.assertEqual(calcular_porcentaje([9], [1, 2]), 0)

    def test_mitad(self):
        self.assertEqual(calcular_porcentaje([1], [1, 2]), 50)

    def test_un_tercio_y_dos_tercios(self):
        self.assertEqual(calcular_porcentaje([1], [1, 2, 3]), 33)
        self.assertEqual(calcular_porcentaje([1, 2], [1, 2, 3]), 67)

    def test_habilidades_de_mas_no_suben_el_porcentaje(self):
        self.assertEqual(calcular_porcentaje([1, 2, 3, 4, 5], [1, 9]), 50)


class PerfilTests(Base):
    def test_cuenta_estudiante_recibe_perfil_automatico(self):
        u = Usuario.objects.create_user(email="x@uni.mx", password="Clave-segura-123", nombre="X")
        self.assertTrue(Estudiante.objects.filter(usuario=u).exists())

    def test_administrador_no_recibe_perfil(self):
        u = Usuario.objects.create_user(
            email="a@uni.mx", password="Clave-segura-123", nombre="A", rol=Usuario.Rol.ADMIN
        )
        self.assertFalse(Estudiante.objects.filter(usuario=u).exists())

    def test_fechas_incoherentes_se_rechazan(self):
        v = Vacante(dependencia=self.dep, titulo="T", descripcion="D", cupos=1,
                    fecha_inicio=date(2027, 5, 1), fecha_fin=date(2027, 4, 1))
        with self.assertRaises(ValidationError):
            v.clean()


class PostularTests(Base):
    def test_postulacion_queda_pendiente_con_su_porcentaje(self):
        e = self.estudiante(1, [self.python])
        v = self.vacante(habilidades=[self.python, self.js])
        p = postular(e, v.pk)
        self.assertEqual(p.estado, Estado.PENDIENTE)
        self.assertEqual(p.porcentaje_match, 50)

    def test_vacante_no_publicada_no_se_puede(self):
        e = self.estudiante(1)
        v = self.vacante(publicada=False)
        with self.assertRaises(PostulacionError):
            postular(e, v.pk)

    def test_solo_una_postulacion_activa(self):
        e = self.estudiante(1)
        a, b = self.vacante(titulo="A", cupos=2), self.vacante(titulo="B", cupos=2)
        postular(e, a.pk)
        with self.assertRaises(PostulacionError):
            postular(e, b.pk)

    def test_cancelar_permite_postularse_a_otra(self):
        e = self.estudiante(1)
        a, b = self.vacante(titulo="A"), self.vacante(titulo="B")
        p = postular(e, a.pk)
        cancelar(p.pk, e)
        postular(e, b.pk)
        self.assertEqual(Postulacion.objects.filter(estudiante=e, estado=Estado.PENDIENTE).count(), 1)

    def test_vacante_llena_no_recibe_postulaciones(self):
        e1, e2 = self.estudiante(1), self.estudiante(2)
        v = self.vacante(cupos=1)
        aceptar(postular(e1, v.pk).pk)
        with self.assertRaises(PostulacionError):
            postular(e2, v.pk)

    def test_porcentaje_minimo(self):
        e = self.estudiante(1, [self.python])
        v = self.vacante(habilidades=[self.python, self.js, self.sql], minimo=60)  # él tiene 33 %
        with self.assertRaises(PostulacionError):
            postular(e, v.pk)
        e.habilidades.add(self.js, self.sql)  # ahora 100 %
        self.assertEqual(postular(e, v.pk).porcentaje_match, 100)

    def test_la_base_de_datos_impide_dos_activas(self):
        e = self.estudiante(1)
        v = self.vacante(cupos=3)
        Postulacion.objects.create(estudiante=e, vacante=v, porcentaje_match=100)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Postulacion.objects.create(estudiante=e, vacante=v, porcentaje_match=100)


class ResolverTests(Base):
    def test_al_llenarse_se_rechazan_las_demas_pendientes(self):
        e1, e2 = self.estudiante(1), self.estudiante(2)
        v = self.vacante(cupos=1)
        p1, p2 = postular(e1, v.pk), postular(e2, v.pk)
        aceptar(p1.pk)
        p1.refresh_from_db(), p2.refresh_from_db()
        self.assertEqual(p1.estado, Estado.ACEPTADA)
        self.assertEqual(p2.estado, Estado.RECHAZADA)
        self.assertEqual(p2.nota, "La vacante se llenó.")

    def test_con_cupo_de_sobra_las_demas_siguen_pendientes(self):
        e1, e2 = self.estudiante(1), self.estudiante(2)
        v = self.vacante(cupos=2)
        p1, p2 = postular(e1, v.pk), postular(e2, v.pk)
        aceptar(p1.pk)
        p2.refresh_from_db()
        self.assertEqual(p2.estado, Estado.PENDIENTE)

    def test_no_se_resuelve_dos_veces(self):
        e = self.estudiante(1)
        p = postular(e, self.vacante().pk)
        aceptar(p.pk)
        with self.assertRaises(PostulacionError):
            aceptar(p.pk)
        with self.assertRaises(PostulacionError):
            rechazar(p.pk)

    def test_rechazada_libera_al_estudiante(self):
        e = self.estudiante(1)
        a, b = self.vacante(titulo="A"), self.vacante(titulo="B")
        rechazar(postular(e, a.pk).pk, "No cumple el perfil")
        postular(e, b.pk)  # no lanza error

    def test_nadie_cancela_la_postulacion_de_otro(self):
        e1, e2 = self.estudiante(1), self.estudiante(2)
        p = postular(e1, self.vacante().pk)
        with self.assertRaises(PostulacionError):
            cancelar(p.pk, e2)

    def test_una_aceptada_ya_no_se_cancela_sola(self):
        e = self.estudiante(1)
        p = postular(e, self.vacante().pk)
        aceptar(p.pk)
        with self.assertRaises(PostulacionError):
            cancelar(p.pk, e)


class ListadoTests(Base):
    def test_ordena_por_porcentaje_y_muestra_cupos(self):
        e = self.estudiante(1, [self.python])
        baja = self.vacante(titulo="Baja", habilidades=[self.js])           # 0 %
        alta = self.vacante(titulo="Alta", habilidades=[self.python], cupos=3)  # 100 %
        self.vacante(titulo="Oculta", publicada=False)
        resultados = vacantes_con_match(e)
        self.assertEqual([r.vacante for r in resultados], [alta, baja])
        self.assertEqual([r.porcentaje for r in resultados], [100, 0])
        self.assertEqual(resultados[0].cupos_disponibles, 3)

    def test_vacante_llena_aparece_sin_cupos(self):
        e1, e2 = self.estudiante(1), self.estudiante(2)
        v = self.vacante(cupos=1)
        aceptar(postular(e1, v.pk).pk)
        r = vacantes_con_match(e2)[0]
        self.assertEqual(r.cupos_disponibles, 0)

    def test_no_hace_una_consulta_por_vacante(self):
        e = self.estudiante(1, [self.python])
        for i in range(8):
            self.vacante(titulo=f"V{i}", habilidades=[self.python, self.js])
        with CaptureQueriesContext(connection) as consultas:
            vacantes_con_match(e)
        self.assertLessEqual(len(consultas), 4)


class ImportarConCarreraTests(Base):
    def test_el_csv_puede_traer_la_carrera(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "e.csv")
            with open(ruta, "w", encoding="utf-8") as f:
                f.write("nombre,email,carrera\nAna,ana@uni.mx,Ing. en Sistemas\nLuis,luis@uni.mx,ing. en sistemas\n")
            call_command("importar_estudiantes", ruta, "--salida", os.path.join(carpeta, "c.csv"), stdout=StringIO())
        ana = Estudiante.objects.get(usuario__email="ana@uni.mx")
        luis = Estudiante.objects.get(usuario__email="luis@uni.mx")
        self.assertEqual(ana.carrera.nombre, "Ing. en Sistemas")
        self.assertEqual(ana.carrera, luis.carrera)  # no duplica la carrera por mayúsculas
