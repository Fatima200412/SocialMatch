from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from servicio import datos_demo as demo
from servicio.models import Carrera, Dependencia, Estudiante, Habilidad, Vacante
from usuarios.models import Usuario


class Command(BaseCommand):
    help = (
        "Carga datos de PRUEBA: carreras, habilidades, dependencias, vacantes, "
        "30 estudiantes y un administrador. Se puede ejecutar varias veces sin duplicar."
    )

    @transaction.atomic
    def handle(self, *args, **opciones):
        if not settings.DEBUG:
            raise CommandError(
                "Este comando crea cuentas con una contraseña conocida. "
                "Solo se permite con DEBUG=True (desarrollo)."
            )

        carreras = {n: Carrera.objects.get_or_create(nombre=n)[0] for n in demo.CARRERAS}
        habilidades = {n: Habilidad.objects.get_or_create(nombre=n)[0] for n in demo.HABILIDADES}

        dependencias = {}
        for nombre, descripcion, contacto, correo in demo.DEPENDENCIAS:
            dependencias[nombre], _ = Dependencia.objects.get_or_create(
                nombre=nombre,
                defaults={"descripcion": descripcion, "contacto_nombre": contacto, "contacto_email": correo},
            )

        hoy = timezone.localdate()
        nuevas_vacantes = 0
        for d in demo.VACANTES:
            vacante, creada = Vacante.objects.get_or_create(
                dependencia=dependencias[d["dependencia"]],
                titulo=d["titulo"],
                defaults={
                    "descripcion": d["descripcion"],
                    "cupos": d["cupos"],
                    "porcentaje_minimo": d["minimo"],
                    "publicada": d["publicada"],
                    "fecha_inicio": hoy + timedelta(days=30),
                    "fecha_fin": hoy + timedelta(days=210),
                },
            )
            if creada:
                vacante.habilidades.set([habilidades[h] for h in d["habilidades"]])
                nuevas_vacantes += 1

        # Se cifra la contraseña una sola vez (es lenta a propósito) y se reutiliza.
        clave_cifrada = make_password(demo.CLAVE_DEMO)

        if not Usuario.objects.filter(email=demo.ADMIN_DEMO["email"]).exists():
            Usuario.objects.create_superuser(
                email=demo.ADMIN_DEMO["email"],
                password=demo.CLAVE_DEMO,
                nombre=demo.ADMIN_DEMO["nombre"],
            )

        nuevos = 0
        for e in demo.estudiantes_demo():
            usuario = Usuario.objects.filter(email=e["email"]).first()
            if usuario is None:
                usuario = Usuario.objects.create(
                    email=e["email"],
                    nombre=e["nombre"],
                    rol=Usuario.Rol.ESTUDIANTE,
                    password=clave_cifrada,
                    debe_cambiar_password=False,  # en la demo entran directo
                )
                nuevos += 1
            perfil = Estudiante.de(usuario)
            perfil.carrera = carreras[e["carrera"]]
            perfil.save(update_fields=["carrera"])
            perfil.habilidades.set([habilidades[h] for h in e["habilidades"]])

        self.stdout.write(self.style.SUCCESS("Datos de prueba listos."))
        self.stdout.write(f"  Estudiantes nuevos: {nuevos} (de {len(demo._NOMBRES)})")
        self.stdout.write(f"  Vacantes nuevas: {nuevas_vacantes} (de {len(demo.VACANTES)})")
        self.stdout.write("")
        self.stdout.write("Para entrar:")
        self.stdout.write(f"  Administrador: {demo.ADMIN_DEMO['email']}")
        mejor = demo.estudiante_destacado()
        self.stdout.write(f"  Un estudiante con buenas coincidencias: {mejor['email']} ({mejor['carrera']})")
        self.stdout.write(f"  Contraseña de todos: {demo.CLAVE_DEMO}")
        self.stdout.write(self.style.WARNING("Son cuentas de prueba: nunca las uses en un sitio real."))
