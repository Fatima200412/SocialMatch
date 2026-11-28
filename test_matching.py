"""
    SE MANEJAN 3 ESCENARIOS POSIBLES PARA DEVOLVER SIEMPRE UN  ENTERO ENTRE 0 Y 100
    
    Caso 1: Estudiante(Carrera y Habilidades = NULL) -> Retorno 0 antes de vectorizar. 
    Se evitan fallos por el texto vacío en el perfil 

    Caso 2: Vacantes con Habilidades registradas. 
        Componente A: Coincidencia % directa con las etiquetas de habilidades Coincidencias / Requeridas 
        el peso del modelo de evaluación)
        
        Componente B: Similitud textual (TF-IDF + coseno). Mide que tanto se parece el perfil textual del Estudiante al texto completo del de la vacante.
            (30% del peso del modelo de evaluacion)
        Formula: roudn(100 * (0.70 * score_habilidades + 0.30 * score_tfidf))

    Caso 3: Vacante sin habilidades registradas: El putntaje sale 100% del componente TF-IDF 
        | round(100* score_tfidf) |, comparando la carrera y habilidades del alumno contra el titulo y descripcion de la vacante.
    
    Texto del estudiante: concatena el nombre de su [carrera] (si no es None) + los nombres de todas sus [habilidades].
    Texto de cada vacante: concatena [titulo] + [descripcion] + los nombres de sus [habilidades]
                      

    PROCESO: 

"""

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
    set_vac = set_est = {h.strip().lower() for h in habilidades_vacante if h and h.strip()}

    #Caso especial: la vacante no pide habilidades registradas -> 100 % TF-IDF
    if not set_vac: 
        return round(100 * score_tfidf)

    #Caso normal: combinación hibrída (70% habilidades directas + 30 TF-IDF)
    score_habilidades = len(set_est & set_vac) / len(set_vac)
    combinado = (peso_habilidades * score_habilidades) + (peso_tfidf * score_tfidf)
    return round(100 * combinado)


#FUNCIÓN INTEGRADORA#
def rankear_vacantes(estudiante, vacantes): 
    """Recibe un perfil de estudiante y una lista de vacantes; devuelve el ranking."""
    texto_est = construir_texto_estudiante(estudiante.get("carrera"), estudiante.get("habilidades", []),)
    tiene_perfil = bool(texto_est)

    textos_vac = [
        construir_texto_vacante(
            v.get("titulo"),
            v.get("descripcion"),
            v.get("habilidades", []),
        )
        for v in vacantes
    ]

    score_tfidf = caLcular_similitudes_tfidf(texto_est, textos_vac)

    resultados = []
    for v, score_tfidf in zip(vacantes, score_tfidf): 
        porcentaje = calcular_score_hibrido(
            habilidades_estudiante=estudiante.get("habilidades", []), 
            habilidades_vacante=v.get("habilidades", []),
            score_tfidf=score_tfidf, 
            estudiante_tiene_perfil=tiene_perfil
        )
        resultados.append({
            "titulo": v["titulo"], 
            "porcentaje": porcentaje,
            "tfidf_puro": round(score_tfidf * 100, 1),
        })

    resultados.sort(key=lambda r: r["porcentaje"], reverse=True)
    return resultados


if __name__ == "__main__":
    vacantes_prueba = [
        {
            "titulo": "Desarrollador Backend Django", 
            "descripcion": "Apoyo en APIs, bases de datos en MySQL y lógica de servidor en Python.", 
            "habilidades": ["Python", "SQL", "Django"],
        },
        { 
            "titulo": "Analista de Datos y Reportes", 
            "descripcion": "Limpieza de datos, tableros y automatización de scripts en Python.", 
            "habilidades": ["Excel", "SQL"], 
        }, 
        { 
            "titulo": "Apoyo en Sistemas Institucionales", 
            "descripcion": "Mantenimiento de sistemas web internos, soporte en ingeniería de software y Python.", 
            "habilidades": [], # Caso sin habilidades registradas 
        }, 
        { 
            "titulo": "Diseño Gráfico para Redes", 
            "descripcion": "Creación de carteles, identidad visual y edición de material institucional.", 
            "habilidades": ["Illustrator", "Photoshop"], 
        },
         
    ]

    escenarios = {
        "1. Perfil afín (Ing. en Software + Python, SQL)": { 
	        "carrera": "Ingeniería de Software", 
	        "habilidades": ["Python", "SQL"], }, 

        "2. Solo carrera afín (sin habilidades cargadas)": { 
	        "carrera": "Ingeniería de Software", 
	        "habilidades": [], }, 

        "3. Estudiante sin carrera ni habilidades": { 
	         "carrera": None, 
	        "habilidades": [], },
    }

    for nombre_escenario, est in escenarios.items(): 
        print(f"\n=== {nombre_escenario} ===")
        for r in rankear_vacantes(est, vacantes_prueba): 
            print(f" {r['porcentaje']:>3}% | {r['titulo']} (TF-IDF: {r['tfidf_puro']}%)")
