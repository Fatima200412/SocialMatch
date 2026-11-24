from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

#1. Tabla de Usuarios 
class Usuario(models.Model):
    ROLES = (
        ('ESTUDIANTE', 'Estudiante'),
        ('ADMINISTRADOR', 'Administrador Universitario'),
    )
    email = models.EmailField(max_length=150, unique=True)
    password_hash = models.CharField(max_length=255)
    rol = models.CharField(max_length=20, choices=ROLES)
    activo = models.BooleanField(default=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'usuarios'

#2. Perfil de Estudiante
class PerfilEstudiante(models.Model):
    usuario = models.OneToOneField(Usuario, on_delete=models.CASCADE)
    codigo_estudiante = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100)
    carrera = models.CharField(max_length=100)
    porcentaje_creditos = models.DecimalField(max_digits=5, decimal_places=2)
    habilidades = models.TextField(blank=True, null=True)
    idiomas = models.TextField(blank=True, null=True)
    intereses = models.TextField(blank=True, null=True)

    class Meta: 
        db_table = 'perfiles_estudiante'

#3. Dependencias Receptoras 
class Dependencia(models.Model): 
    nombre_dependencia = models.CharField(max_length=150)
    responsable = models.CharField(max_length=150, blank=True, null=True)
    contacto = models.CharField(max_length=150, blank=True, null=True)
    rfc_clave = models.CharField(max_length=30, blank=True, null=True)
    direccion = models.TextField(blank=True, null=True)
    telefono = models.CharField(max_length=20, blank=True, null=True)
    activa = models.BooleanField(default=True)

    class Meta: 
        db_table = 'dependencias'

#4. Vacantes / Plazas
class Vacante(models.Model): 
    MODALIDADES = (
        ('PRESENCIAL', 'Presencial'), 
        ('VIRTUAL', 'Virtual'), 
        ('MIXTO', 'Mixto'),
    )
    ESTADOS = (
        ('BORRADOR', 'Borrador'),
        ('PENDIENTE_APROBACION', 'Pendiente de Aprobación'), 
        ('PUBLICADA', 'Publicada'), 
        ('RECHAZADA', 'Rechazada')
    )
    dependencia = models.ForeignKey(Dependencia, on_delete=models.CASCADE)
    titulo = models.CharField(max_length=150) 
    descripcion = models.TextField() 
    perfil_requerido = models.TextField(blank=True, null=True) 
    cupos_totales = models.IntegerField() 
    cupos_disponibles = models.IntegerField() 
    modalidad = models.CharField(max_length=15, choices=MODALIDADES, default='PRESENCIAL') 
    horario = models.CharField(max_length=100, blank=True, null=True) 
    estado = models.CharField(max_length=25, choices=ESTADOS, default='PENDIENTE_APROBACION') 
    fecha_creacion = models.DateTimeField(auto_now_add=True) 

    class Meta: 
        db_table = 'vacantes'


#5. Postulaciones
class Postulacion(models.Model): 
    ESTADOS = ( 
	    ('ENVIADA', 'Enviada'), 
        ('ACEPTADA', 'Aceptada'), 
        ('RECHAZADA', 'Rechazada'), 
    ) 
    estudiante = models.ForeignKey(PerfilEstudiante, on_delete=models.CASCADE) 
    vacante = models.ForeignKey(Vacante, on_delete=models.CASCADE) 
    fecha_postulacion = models.DateTimeField(auto_now_add=True) 
    estado = models.CharField(max_length=15, choices=ESTADOS, default='ENVIADA') 
    observaciones = models.TextField(blank=True, null=True) 

    class Meta: 
        db_table = 'postulaciones' 


#6. Reportes de Comisión 
class ReporteComision(models.Model): 
    ESTADOS = ( 
        ('PENDIENTE', 'Pendiente'), 
        ('APROBADO', 'Aprobado'), 
        ('RECHAZADO', 'Rechazado'), 
    ) 
    postulacion = models.ForeignKey(Postulacion, on_delete=models.CASCADE) 
    archivo_url = models.CharField(max_length=255) 
    horas_declaradas = models.IntegerField() 
    fecha_subida = models.DateTimeField(auto_now_add=True) 
    estado = models.CharField(max_length=15, choices=ESTADOS, default='PENDIENTE') 
    observaciones_admin = models.TextField(blank=True, null=True) 

    class Meta: 
        db_table = 'reportes_comision' 


# 7. Reseñas Anónimas 
class Resena(models.Model): 
	dependencia = models.ForeignKey(Dependencia, on_delete=models.CASCADE) 
	calificacion = models.PositiveSmallIntegerField( 
		validators=[MinValueValidator(1), 	MaxValueValidator(5)] 
	) 
	comentario = models.TextField(blank=True, null=True) 
	fecha = models.DateTimeField(auto_now_add=True) 
	
	class Meta: 
		db_table = 'resenas' 

# Create your models here.
