# SocialMatch


SocialMatch es una plataforma web para la gestión del servicio social universitario. El sistema permite administrar estudiantes, dependencias, vacantes, postulaciones, asignaciones, jornadas y otros procesos relacionados con el servicio social.

## Tecnologías

- Python 3.13
- Django 5.2 LTS
- PostgreSQL
- HTML5, CSS3 y JavaScript
- Bootstrap 5
- Git y GitHub

## Requisitos

Antes de ejecutar el proyecto es necesario contar con:

- Python 3.13 o compatible con el proyecto.
- PostgreSQL.
- Git.
- Visual Studio Code u otro editor compatible.

## Instalación del proyecto

### 1. Clonar el repositorio

```bash
git clone <URL_DEL_REPOSITORIO>
cd SocialMatch
```

### 2. Cambiar a la rama de desarrollo

```bash
git switch develop
git pull origin develop
```

### 3. Crear el entorno virtual

```bash
python -m venv venv
```

En Windows PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

### 4. Instalar las dependencias

```bash
pip install -r requirements.txt
```

## Configuración de PostgreSQL

Ingresar a PostgreSQL con un usuario administrador:

```bash
psql -U postgres
```

Crear un usuario para la aplicación:

```sql
CREATE USER socialmatch_user WITH PASSWORD 'TU_CONTRASEÑA';
```

Crear la base de datos:

```sql
CREATE DATABASE socialmatch OWNER socialmatch_user;
```

Salir de PostgreSQL:

```text
\q
```

Cada desarrollador puede utilizar una contraseña local diferente para `socialmatch_user`.

## Variables de entorno

El proyecto utiliza un archivo `.env` para almacenar información local y sensible.

Crear un archivo `.env` en la raíz del proyecto tomando como referencia `.env.example`:

```text
DEBUG=True

DB_NAME=socialmatch
DB_USER=socialmatch_user
DB_PASSWORD=TU_CONTRASEÑA
DB_HOST=localhost
DB_PORT=5432
```

El archivo `.env` no debe subirse al repositorio.

## Preparar Django

Ejecutar las migraciones:

```bash
python manage.py migrate
```

Comprobar la configuración:

```bash
python manage.py check
```

Iniciar el servidor:

```bash
python manage.py runserver
```

El servidor de desarrollo de Django estará disponible en el puerto local indicado por Django en la terminal.

## Flujo de trabajo con Git

La rama `main` contiene las versiones estables del proyecto.

La rama `develop` se utiliza para integrar el trabajo del equipo.

Cada actividad debe realizarse en una rama independiente creada desde `develop`.

Ejemplo:

```bash
git switch develop
git pull origin develop
git switch -c feature/nombre-actividad
```

Después de desarrollar y probar:

```bash
git add .
git commit -m "descripcion del cambio"
git push -u origin feature/nombre-actividad
```

Posteriormente se debe crear un Pull Request hacia `develop`.

Flujo general:

```text
develop
   ↓
feature/...
   ↓
desarrollo y pruebas
   ↓
commit
   ↓
push
   ↓
Pull Request
   ↓
revisión
   ↓
develop
   ↓
pruebas de integración
   ↓
main
```

No se debe trabajar directamente sobre `main`.
=======
Plataforma web para la gestión de servicio social universitario.

## Base de Datos 
El script de creación para MySQL se encuentra en base_datos_sm.sql.

## Instrucciones de instalación local: 
1. Importar la base de datos en MySQL:
   'source base_datos_sm.sql'
2. Configurar las credenciales de la aplicación 

