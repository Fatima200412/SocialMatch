"""Compatibilidad entre un estudiante y una vacante.

Cálculo (simple y explicable): de las habilidades que pide la vacante, ¿qué
porcentaje tiene el estudiante?  Ej.: la vacante pide Python, SQL y Excel y el
alumno tiene Python y Excel → 2 de 3 = 67 %.

Una vacante que no pide habilidades es compatible con todos (100 %).
"""
from collections import namedtuple
from django.db.models import Count, Q
from .models import Postulacion, Vacante
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

#lista basica de conectores y articulos 
STOP_WORD_ESP = [
    "a", "al", "algo", "algunas", "algunos", "ante", "antes", 
    "como", "con", "contra", "cual", "cuando", "de", "del", 
    "desde", "donde", "durante", "e", "el", "ella", "ellas", 
    "ellos", "en", "entre", "era", "esa", "esas", "ese", "eso", 
    "esos", "esta", "estas", "este", "esto", "estos", "fue", 
    "ha", "han", "hasta", "hay", "la", "las", "le", "les", 
    "lo", "los", "mas", "me", "mi", "mis", "muy", "ni", 
    "no", "nos", "o", "para", "pero", "por", "porque", 
    "que", "quien", "se", "sin", "sobre", "su", "sus", 
    "tambien", "te", "tenia", "tiene", "todo", "todos", 
    "tu", "tus", "un", "una", "unas", "uno", "unos", "y", 
    "ya", 
]

def construir_texto_estudiante(carrera, habilidades): 
    """Une la carrera y las habilidades del estudiante en un solo texto limpio"""
    partes = []
    if carrera: 
        partes.append(carrera.strip())
    if habilidades: 
        partes.extend(h.strip() for h in habilidades if h and h.strip())
    return " ".join(partes).lower()

def construir_texto_vacante(titulo, descripcion, habilidades):
    """Une titulo, descripcion y habilidades de la vacante en un solo texto limpio"""
    partes = []
    if titulo: 
        partes.append(titulo.strip())
    if descripcion: 
        partes.append(descripcion.strip())
    if habilidades: 
        partes.extend(h.strip() for h in habilidades if h and h.strip())
    return " ".join(partes).lower()

def caLcular_similitudes_tfidf(texto_estudiante, texto_vacantes): 
    """Calcula la similitud del coseno (0.0 a 1.0) entre el estudiante y cada vacante"""
    if not texto_estudiante or not texto_vacantes: 
        return [0.0] * len(texto_vacantes)
    
    corpus = [texto_estudiante] + texto_vacantes
    vectorizador = TfidfVectorizer(stop_words=STOP_WORD_ESP)

    try: 
        #convierte las palabras en vectores numéricos 
        matriz_tfidf = vectorizador.fit_transform(corpus)
    except ValueError: 
        #Por si todos los textos quedaran vacios tras filtrar stop words
        return [0.0] * len(texto_vacantes)

    similitudes = cosine_similarity(matriz_tfidf[0:1], matriz_tfidf[1:])[0]
    return [float(s) for s in similitudes]

def calcular_score_hibrido(
        habilidades_estudiante, 
        habilidades_vacante, 
        score_tfidf, 
        estudiante_tiene_perfil=True, 
        peso_habilidades=0.70,
        peso_tfidf=0.30, 
):
    """Combina coincidencia directa de habilidades con similitud TF-IDF (0 a 100)"""
    if not estudiante_tiene_perfil: 
        return 0

    set_est = {h.strip().lower() for h in habilidades_estudiante if h and h.strip()}
    set_vac = {h.strip().lower() for h in habilidades_vacante if h and h.strip()}

    #Caso especial: la vacante no pide habilidades registradas -> 100 % TF-IDF
    if not set_vac: 
        return round(100 * score_tfidf)

    #Caso normal: combinación hibrída (70% habilidades directas + 30 TF-IDF)
    score_habilidades = len(set_est & set_vac) / len(set_vac)
    combinado = (peso_habilidades * score_habilidades) + (peso_tfidf * score_tfidf)
    return round(100 * combinado)

ResultadoVacante = namedtuple(
    "ResultadoVacante", "vacante porcentaje cupos_disponibles cumple_minimo"
)

def calcular_porcentaje(habilidades_estudiante, habilidades_vacante):
    """Recibe dos colecciones de ids (o de cualquier valor comparable)."""
    requeridas = set(habilidades_vacante)
    if not requeridas:
        return 100
    return round(100 * len(requeridas & set(habilidades_estudiante)) / len(requeridas))

def vacantes_con_match(estudiante):
    """Vacantes publicadas con su porcentaje hibrido para este estudiante, de mayor a menor."""
    carrera_est = estudiante.carrera.nombre if estudiante.carrera else None
    habs_est = list(estudiante.habilidades.values_list("nombre", flat=True))
    texto_est = construir_texto_estudiante(carrera_est, habs_est)
    tiene_perfil = bool(texto_est)

    vacantes = list(
        Vacante.objects.filter(publicada=True)
        .select_related("dependencia")
        .prefetch_related("habilidades")
        .annotate(
            ocupados=Count(
                "postulaciones", 
                filter=Q(postulaciones__estado=Postulacion.Estado.ACEPTADA)
            )
        )
    )

    habs_por_vacante = [[h.nombre for h in v.habilidades.all()] for v in vacantes]
    textos_vac = [
        construir_texto_vacante(v.titulo, v.descripcion, habs)
        for v, habs in zip(vacantes, habs_por_vacante)
    ]
    scores_tfidf = caLcular_similitudes_tfidf(texto_est, textos_vac)

    resultados = []
    for v, habs_vac, scores_tfidf in zip(vacantes, habs_por_vacante, scores_tfidf): 
        porcentaje = calcular_score_hibrido(
            habilidades_estudiante=habs_est, 
            habilidades_vacante=habs_vac, 
            score_tfidf=scores_tfidf, 
            estudiante_tiene_perfil=tiene_perfil,
        )

        resultados.append(
            ResultadoVacante(
                vacante=v, 
                porcentaje=porcentaje, 
                cupos_disponibles=max(v.cupos - v.ocupados, 0),
                cumple_minimo=porcentaje >= v.porcentaje_minimo,
            )
        )
    resultados.sort(key=lambda r: r.porcentaje, reverse=True)
    return resultados



###

