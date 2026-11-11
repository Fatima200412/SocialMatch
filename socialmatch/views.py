from django.shortcuts import render


def inicio(request):
    return render(request, 'inicio.html')


def vacantes(request):
    # DATOS DE MENTIRA: se borran cuando exista el modelo Vacante.
    # Después será:  vacantes = Vacante.objects.all()
    vacantes = [
        {"titulo": "Apoyo en biblioteca", "dependencia": "Biblioteca Central",
         "descripcion": "Catalogación y atención a usuarios.", "horas": 480},
        {"titulo": "Soporte de cómputo", "dependencia": "Centro de Cómputo",
         "descripcion": "Mantenimiento básico de equipos.", "horas": 480},
        {"titulo": "Taller de lectura", "dependencia": "Casa de la Cultura",
         "descripcion": "Apoyo en talleres para niños.", "horas": 480},
    ]
    return render(request, 'vacantes/lista.html', {"vacantes": vacantes})
