-- ============================================================
-- CREACIÓN DE BASE DE DATOS MYSQL - SOCIALMATCH 
-- Nota: Las tablas reales las genera Django con:
-- python manage.py migrate
-- ============================================================

CREATE DATABASE IF NOT EXISTS socialmatch_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;


/*
  --ESQUEMA INICIAL NO EJECUTAR (solo referencia - Django Carga los atributos actuales)
  CREATE DATABASE IF NOT EXISTS socialmatch_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE socialmatch_db;

-- 1. Tabla de Usuarios (Autenticación y Roles)
CREATE TABLE IF NOT EXISTS usuarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    rol ENUM('ESTUDIANTE', 'ENCARGADO', 'ADMINISTRADOR') NOT NULL,
    activo BOOLEAN DEFAULT TRUE,
    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 2. Tabla de Perfiles de Estudiante
CREATE TABLE IF NOT EXISTS perfiles_estudiante (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario_id INT NOT NULL UNIQUE,
    codigo_estudiante VARCHAR(20) NOT NULL UNIQUE,
    nombre VARCHAR(100) NOT NULL,
    apellidos VARCHAR(100) NOT NULL,
    carrera VARCHAR(100) NOT NULL,
    porcentaje_creditos DECIMAL(5,2) NOT NULL,
    habilidades TEXT,
    idiomas TEXT,
    intereses TEXT,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 3. Tabla de Dependencias Receptoras
CREATE TABLE IF NOT EXISTS dependencias (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario_encargado_id INT NOT NULL UNIQUE,
    nombre_dependencia VARCHAR(150) NOT NULL,
    rfc_clave VARCHAR(30),
    direccion TEXT,
    telefono VARCHAR(20),
    FOREIGN KEY (usuario_encargado_id) REFERENCES usuarios(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 4. Tabla de Vacantes / Plazas
CREATE TABLE IF NOT EXISTS vacantes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    dependencia_id INT NOT NULL,
    titulo VARCHAR(150) NOT NULL,
    descripcion TEXT NOT NULL,
    perfil_requerido TEXT,
    cupos_totales INT NOT NULL,
    cupos_disponibles INT NOT NULL,
    modalidad ENUM('PRESENCIAL', 'VIRTUAL', 'MIXTO') DEFAULT 'PRESENCIAL',
    horario VARCHAR(100),
    estado ENUM('BORRADOR', 'PENDIENTE_APROBACION', 'PUBLICADA', 'RECHAZADA') DEFAULT 'PENDIENTE_APROBACION',
    fecha_creacion DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (dependencia_id) REFERENCES dependencias(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 5. Tabla de Postulaciones (Regla de negocio: 1 activa a la vez)
CREATE TABLE IF NOT EXISTS postulaciones (
    id INT AUTO_INCREMENT PRIMARY KEY,
    estudiante_id INT NOT NULL,
    vacante_id INT NOT NULL,
    fecha_postulacion DATETIME DEFAULT CURRENT_TIMESTAMP,
    estado ENUM('ENVIADA', 'ACEPTADA', 'RECHAZADA') DEFAULT 'ENVIADA',
    observaciones TEXT,
    FOREIGN KEY (estudiante_id) REFERENCES perfiles_estudiante(id) ON DELETE CASCADE,
    FOREIGN KEY (vacante_id) REFERENCES vacantes(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Restricción a nivel de base de datos para impedir más de 1 postulación 'ENVIADA' activa por estudiante
CREATE UNIQUE INDEX idx_unica_postulacion_activa 
ON postulaciones (estudiante_id, (IF(estado = 'ENVIADA', 1, NULL)));

-- 6. Tabla de Reportes de Comisión (Gestión Documental de Jornadas)
CREATE TABLE IF NOT EXISTS reportes_comision (
    id INT AUTO_INCREMENT PRIMARY KEY,
    postulacion_id INT NOT NULL,
    archivo_url VARCHAR(255) NOT NULL,
    horas_declaradas INT NOT NULL,
    fecha_subida DATETIME DEFAULT CURRENT_TIMESTAMP,
    estado ENUM('PENDIENTE', 'APROBADO', 'RECHAZADO') DEFAULT 'PENDIENTE',
    observaciones_encargado TEXT,
    FOREIGN KEY (postulacion_id) REFERENCES postulaciones(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 7. Tabla de Reseñas Anónimas
CREATE TABLE IF NOT EXISTS resenas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    dependencia_id INT NOT NULL,
    calificacion TINYINT CHECK (calificacion BETWEEN 1 AND 5),
    comentario TEXT,
    fecha DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (dependencia_id) REFERENCES dependencias(id) ON DELETE CASCADE
) ENGINE=InnoDB;

USE socialmatch_db;
SELECT * FROM usuarios;
*/

