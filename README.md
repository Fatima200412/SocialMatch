# SocialMatch

SocialMatch es una plataforma web para la gestión del servicio social universitario. El sistema permite administrar estudiantes, dependencias, vacantes, postulaciones y asignaciones, así como consultar información relacionada con el servicio social.

## Tecnologías

- Python 3.13
- Django 5.2 LTS
- MySQL 8.0
- Scikit-learn (TF-IDF y similitud del coseno)
- HTML5, CSS3 y JavaScript
- Bootstrap 5
- Git y GitHub

## Requisitos

Antes de ejecutar el proyecto es necesario contar con:

- Python 3.13.
- MySQL Server 8.0 instalado y en ejecución.
- Git.
- Visual Studio Code u otro editor compatible.

## Instalación del proyecto

### 1. Clonar el repositorio

```bash
git clone https://github.com/Fatima200412/SocialMatch.git
cd SocialMatch
```

### 2. Seleccionar la versión estable

```bash
git switch main
git pull origin main
```

### 3. Crear el entorno virtual

```bash
python -m venv venv
```

En Windows PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\venv\Scripts\Activate.ps1
```

En Linux o macOS:

```bash
source venv/bin/activate
```

### 4. Instalar las dependencias

```bash
python -m pip install -r requirements.txt
```

El archivo requirements.txt incluye las dependencias necesarias para ejecutar Django, establecer la conexión con MySQL y utilizar el algoritmo de compatibilidad basado en scikit-learn.

Comprobar la instalación:

```bash
python -m pip check
```

## Configuración de MySQL

Ingresar a MySQL con un usuario administrador:

```bash
mysql -u root -p
```

Crear la base de datos:

```sql
CREATE DATABASE IF NOT EXISTS socialmatch_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
```

Salir de MySQL:

```sql
exit;
```

El repositorio también incluye el archivo base_datos_sm.sql, que contiene la instrucción de creación de la base de datos.

El esquema inicial incluido como comentario en dicho archivo se conserva únicamente como referencia. Las tablas utilizadas actualmente por el sistema se generan mediante las migraciones de Django.

## Variables de entorno

El proyecto utiliza un archivo .env para almacenar la contraseña local de MySQL.

Crear el archivo .env en la raíz del proyecto tomando como referencia .env.example.

En Windows PowerShell:

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
```

Configurar la contraseña correspondiente al usuario local de MySQL:

```text
DB_PASSWORD=TU_CONTRASEÑA
```

La configuración actual de la conexión se encuentra definida en socialmatch/settings.py:

| Parámetro | Valor |
|---|---|
| Motor | MySQL |
| Base de datos | socialmatch_db |
| Usuario | root |
| Host | 127.0.0.1 |
| Puerto | 3306 |

Actualmente, la contraseña se obtiene mediante una variable de entorno. Los demás parámetros de conexión están definidos directamente en settings.py.

El archivo .env contiene información sensible y no debe subirse al repositorio.

Esta configuración está destinada al desarrollo local y no debe utilizarse directamente en producción.

## Preparar Django

### 1. Ejecutar las migraciones

```bash
python manage.py migrate
```

### 2. Comprobar la configuración

```bash
python manage.py check
```

### 3. Iniciar el servidor

```bash
python manage.py runserver
```

El servidor de desarrollo estará disponible en:

http://127.0.0.1:8000/

## Algoritmo de compatibilidad

SocialMatch incorpora un algoritmo híbrido para calcular la compatibilidad entre los perfiles de los estudiantes y las vacantes disponibles.

El algoritmo utiliza la coincidencia de habilidades y técnicas de procesamiento de texto mediante TF-IDF y similitud del coseno, implementadas con scikit-learn.

## Flujo de trabajo con Git

La rama main contiene la versión integrada del proyecto.

Cada actividad debe realizarse en una rama independiente, utilizando como base la rama de integración acordada por el equipo.

Ejemplo de creación de una rama a partir de main:

```bash
git fetch origin
git switch -c feature/nombre-actividad origin/main
```

Después de desarrollar y probar los cambios:

```bash
git status
git add nombre-del-archivo
git commit -m "descripcion del cambio"
git push -u origin feature/nombre-actividad
```

Posteriormente se debe crear un Pull Request hacia la rama de integración acordada por el equipo.

Los cambios deben revisarse y validarse antes de integrarse.

No se debe trabajar directamente sobre main.
