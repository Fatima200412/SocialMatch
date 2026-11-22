from django.shortcuts import render
from usuarios.decorators import rol_requerido
from usuarios.models import Usuario


def inicio(request):
    return render(request, 'inicio.html')

