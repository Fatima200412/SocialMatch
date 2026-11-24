from django.contrib import admin
from django.urls import path, include
from . import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.inicio, name='inicio'),
    path('usuarios/', include('usuarios.urls')),
    path('', include('servicio.urls')),
]
