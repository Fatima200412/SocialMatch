"""Datos de PRUEBA para SocialMatch (todo es ficticio).

Este módulo no usa Django a propósito: solo define los datos. Los carga el
comando `python manage.py cargar_datos_demo`.
"""
import random
import unicodedata

DOMINIO = "universidad.edu.mx"
CLAVE_DEMO = "Demo-socialmatch-2026"
ADMIN_DEMO = {"email": f"admin@{DOMINIO}", "nombre": "Administrador Demo"}

# Habilidades que es normal que tenga cada carrera (de aquí salen las de cada estudiante).
HABILIDADES_POR_CARRERA = {
    "Ingeniería en Sistemas": [
        "Python", "JavaScript", "HTML y CSS", "SQL", "Django", "Soporte técnico", "Redes",
        "Trabajo en equipo",
    ],
    "Administración de Empresas": [
        "Excel", "Redacción", "Atención al cliente", "Organización de archivos",
        "Redes sociales", "Trabajo en equipo", "Inglés",
    ],
    "Contaduría": [
        "Contabilidad básica", "Excel", "Estadística", "Organización de archivos",
        "Atención al cliente",
    ],
    "Diseño Gráfico": [
        "Diseño gráfico", "Photoshop", "Redes sociales", "HTML y CSS", "Redacción",
        "Trabajo en equipo",
    ],
    "Psicología": [
        "Orientación psicológica", "Manejo de grupos", "Redacción", "Enseñanza",
        "Estadística", "Atención al cliente",
    ],
}

CARRERAS = list(HABILIDADES_POR_CARRERA)
HABILIDADES = sorted({h for lista in HABILIDADES_POR_CARRERA.values() for h in lista})

# (nombre, descripción, contacto, correo de contacto)
DEPENDENCIAS = [
    ("Biblioteca Central", "Préstamo, catalogación y archivo de libros.", "Rosa Martínez", "biblioteca@" + DOMINIO),
    ("Centro de Cómputo", "Laboratorios y sistemas de la universidad.", "Mario Salinas", "computo@" + DOMINIO),
    ("Casa de la Cultura", "Talleres, eventos y difusión cultural.", "Elena Barrios", "cultura@" + DOMINIO),
    ("Clínica Universitaria", "Atención y orientación a la comunidad.", "Dr. Pablo Estrada", "clinica@" + DOMINIO),
    ("Finanzas Estudiantiles", "Becas, pagos y contabilidad estudiantil.", "Laura Pineda", "finanzas@" + DOMINIO),
]

# La vacante 7 tiene un solo cupo, para probar que se llena y deja de mostrar "Postularme".
# La última no está publicada, para probar que los estudiantes no la ven.
VACANTES = [
    dict(dependencia="Biblioteca Central", titulo="Apoyo en catalogación digital",
         descripcion="Capturar y ordenar el catálogo de libros en el sistema y atender a usuarios.",
         cupos=3, minimo=0, publicada=True,
         habilidades=["Organización de archivos", "Excel", "Atención al cliente"]),
    dict(dependencia="Centro de Cómputo", titulo="Soporte técnico a laboratorios",
         descripcion="Mantenimiento básico de equipos, redes y software de los laboratorios.",
         cupos=2, minimo=30, publicada=True,
         habilidades=["Soporte técnico", "Redes", "Trabajo en equipo"]),
    dict(dependencia="Centro de Cómputo", titulo="Desarrollo del sitio web institucional",
         descripcion="Programar y mantener páginas del sitio de la universidad.",
         cupos=2, minimo=50, publicada=True,
         habilidades=["Python", "Django", "HTML y CSS", "SQL"]),
    dict(dependencia="Casa de la Cultura", titulo="Difusión en redes sociales",
         descripcion="Crear publicaciones y materiales gráficos para los eventos culturales.",
         cupos=2, minimo=0, publicada=True,
         habilidades=["Redes sociales", "Diseño gráfico", "Redacción"]),
    dict(dependencia="Casa de la Cultura", titulo="Talleres de lectura para niños",
         descripcion="Apoyar en la preparación y dirección de talleres de lectura infantil.",
         cupos=4, minimo=0, publicada=True,
         habilidades=["Enseñanza", "Manejo de grupos", "Redacción"]),
    dict(dependencia="Clínica Universitaria", titulo="Orientación y primer contacto",
         descripcion="Recibir a las personas, orientarlas y apoyar en actividades de bienestar.",
         cupos=2, minimo=30, publicada=True,
         habilidades=["Orientación psicológica", "Atención al cliente", "Manejo de grupos"]),
    dict(dependencia="Finanzas Estudiantiles", titulo="Apoyo contable de becas",
         descripcion="Conciliar pagos y llevar el control de becas en hojas de cálculo.",
         cupos=1, minimo=50, publicada=True,
         habilidades=["Contabilidad básica", "Excel", "Estadística"]),
    dict(dependencia="Biblioteca Central", titulo="Archivo histórico (borrador)",
         descripcion="Digitalizar documentos antiguos. Aún no se publica.",
         cupos=2, minimo=0, publicada=False,
         habilidades=["Organización de archivos", "Redacción"]),
]

_NOMBRES = [
    "Ana", "Luis", "María", "Carlos", "Sofía", "Jorge", "Valeria", "Diego", "Fernanda", "Miguel",
    "Daniela", "Andrés", "Camila", "Ricardo", "Paola", "Javier", "Gabriela", "Eduardo", "Karla",
    "Alejandro", "Mariana", "Héctor", "Lucía", "Rodrigo", "Natalia", "Pablo", "Renata", "Iván",
    "Citlali", "Emilio",
]
_APELLIDOS = [
    "García", "Hernández", "López", "Martínez", "González", "Pérez", "Rodríguez", "Sánchez",
    "Ramírez", "Cruz", "Flores", "Gómez", "Morales", "Vázquez", "Reyes", "Jiménez", "Torres",
    "Díaz", "Gutiérrez", "Ruiz", "Mendoza", "Aguilar", "Ortiz", "Castillo", "Romero", "Álvarez",
    "Chávez", "Rivera", "Juárez", "Salazar",
]


def _sin_acentos(texto):
    limpio = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return limpio.lower().replace(" ", "")


def estudiantes_demo():
    """30 estudiantes ficticios. Siempre salen los mismos (la semilla es fija)."""
    azar = random.Random(42)
    resultado = []
    for i, nombre in enumerate(_NOMBRES):
        apellido1 = _APELLIDOS[(i * 7) % 30]
        apellido2 = _APELLIDOS[(i * 11 + 3) % 30]
        carrera = CARRERAS[i % len(CARRERAS)]
        posibles = HABILIDADES_POR_CARRERA[carrera]
        cuantas = min(azar.randint(2, 5), len(posibles))
        resultado.append(
            {
                "nombre": f"{nombre} {apellido1} {apellido2}",
                "email": f"{_sin_acentos(nombre)}.{_sin_acentos(apellido1)}@{DOMINIO}",
                "carrera": carrera,
                "habilidades": sorted(azar.sample(posibles, cuantas)),
            }
        )
    return resultado


def estudiante_destacado():
    """El estudiante con mejores coincidencias: buen ejemplo para mostrar en una demo."""

    def porcentaje(propias, pedidas):
        return 100 if not pedidas else round(100 * len(set(pedidas) & set(propias)) / len(pedidas))

    publicadas = [v for v in VACANTES if v["publicada"]]
    return max(
        estudiantes_demo(),
        key=lambda e: sum(porcentaje(e["habilidades"], v["habilidades"]) for v in publicadas),
    )
