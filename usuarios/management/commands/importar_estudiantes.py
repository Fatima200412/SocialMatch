import csv
import secrets
from datetime import datetime

from django.apps import apps
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email

from usuarios.models import Usuario

# Sin letras ni números que se confunden (0/O, 1/l/I) para que sea fácil de dictar.
ALFABETO = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def clave_temporal(largo=10):
    return "".join(secrets.choice(ALFABETO) for _ in range(largo))


class Command(BaseCommand):
    help = (
        "Da de alta cuentas desde un CSV con las columnas 'nombre' y 'email' "
        "(y opcionalmente 'carrera'). "
        "Genera una contraseña temporal por persona y la guarda en un archivo de credenciales."
    )

    def add_arguments(self, parser):
        parser.add_argument("csv", help="Ruta del archivo CSV (columnas: nombre, email)")
        parser.add_argument(
            "--rol",
            choices=[r.value for r in Usuario.Rol],
            default=Usuario.Rol.ESTUDIANTE.value,
            help="Rol de las cuentas creadas (por defecto: estudiante)",
        )
        parser.add_argument(
            "--dominio",
            help="Si se indica (ej. universidad.edu.mx), rechaza correos de otros dominios",
        )
        parser.add_argument(
            "--salida",
            help="Archivo donde se guardan las contraseñas temporales "
                 "(por defecto credenciales_FECHA.csv)",
        )

    def handle(self, *args, **opciones):
        salida = opciones["salida"] or f"credenciales_{datetime.now():%Y%m%d_%H%M%S}.csv"
        dominio = (opciones["dominio"] or "").lower().lstrip("@")

        try:
            # utf-8-sig: Excel agrega una marca invisible al inicio del archivo.
            archivo = open(opciones["csv"], newline="", encoding="utf-8-sig")
        except OSError as error:
            raise CommandError(f"No se pudo abrir el CSV: {error}")

        creados, omitidos, errores = [], [], []

        with archivo:
            muestra = archivo.read(2048)
            archivo.seek(0)
            try:
                # Excel en español guarda con ';' en lugar de ','
                dialecto = csv.Sniffer().sniff(muestra, delimiters=",;")
            except csv.Error:
                dialecto = csv.excel
            lector = csv.DictReader(archivo, dialect=dialecto)

            if not lector.fieldnames:
                raise CommandError("El CSV está vacío.")
            lector.fieldnames = [c.strip().lower() for c in lector.fieldnames]
            if not {"nombre", "email"} <= set(lector.fieldnames):
                raise CommandError("El CSV debe tener las columnas 'nombre' y 'email'.")

            for numero, fila in enumerate(lector, start=2):  # la fila 1 es el encabezado
                nombre = (fila.get("nombre") or "").strip()
                email = (fila.get("email") or "").strip().lower()
                carrera = (fila.get("carrera") or "").strip()

                if not nombre or not email:
                    errores.append((numero, email, "falta nombre o correo"))
                    continue
                try:
                    validate_email(email)
                except ValidationError:
                    errores.append((numero, email, "correo no válido"))
                    continue
                if dominio and not email.endswith("@" + dominio):
                    errores.append((numero, email, f"no es del dominio {dominio}"))
                    continue
                if Usuario.objects.filter(email__iexact=email).exists():
                    omitidos.append(email)
                    continue

                clave = clave_temporal()
                usuario = Usuario.objects.create_user(
                    email=email,
                    password=clave,
                    nombre=nombre,
                    rol=opciones["rol"],
                    debe_cambiar_password=True,
                )
                if carrera and opciones["rol"] == Usuario.Rol.ESTUDIANTE:
                    self._asignar_carrera(usuario, carrera)
                creados.append((nombre, email, clave))

        if creados:
            with open(salida, "w", newline="", encoding="utf-8-sig") as f:
                escritor = csv.writer(f)
                escritor.writerow(["nombre", "email", "contraseña_temporal"])
                escritor.writerows(creados)

        self.stdout.write(self.style.SUCCESS(f"Cuentas creadas: {len(creados)}"))
        if omitidos:
            self.stdout.write(f"Ya existían (omitidas): {len(omitidos)}")
        for numero, email, motivo in errores:
            self.stdout.write(self.style.WARNING(f"Fila {numero} ({email or 'sin correo'}): {motivo}"))
        if creados:
            self.stdout.write(
                self.style.WARNING(
                    f"Contraseñas temporales guardadas en: {salida}\n"
                    "Es un archivo sensible: entrégalas y bórralo; no lo subas a Git."
                )
            )

    def _asignar_carrera(self, usuario, nombre_carrera):
        """Si la app 'servicio' está instalada, guarda la carrera en el perfil del estudiante."""
        if not apps.is_installed("servicio"):
            return
        Carrera = apps.get_model("servicio", "Carrera")
        Estudiante = apps.get_model("servicio", "Estudiante")
        carrera = (
            Carrera.objects.filter(nombre__iexact=nombre_carrera).first()
            or Carrera.objects.create(nombre=nombre_carrera)
        )
        Estudiante.objects.update_or_create(usuario=usuario, defaults={"carrera": carrera})
