-- =====================================================================================
-- BASE DE DATOS: sistema_helvetas  (HELVETAS Bolivia)  -  versión corregida
-- Para MySQL / MariaDB (XAMPP). Importar en phpMyAdmin: pestaña «Importar» -> elegir este archivo.
--
-- Qué se corrigió respecto a BD_3_dic.sql:
--  1. Ya NO borra la base: se puede importar varias veces sin perder lo que ya se guardó
--     (todo es CREATE ... IF NOT EXISTS y los datos de ejemplo no se repiten).
--     Si ya tenías la base de BD_3_dic.sql, este archivo la actualiza sin borrar nada.
--  2. Tildes bien: utf8mb4 en la base y en todas las tablas.
--  3. Fechas en DATETIME (antes TIMESTAMP): sin límite del año 2038 y sin que fecha_inicio
--     se cambie sola cuando se actualiza el avance.
--  4. usuarios.foto: la foto de perfil queda guardada en la base.
--  5. Rol «Super Administrador» y el usuario «super» (para la tercera interfaz y la bitácora).
--  6. auditoria (bitácora): guarda también los intentos con usuarios que no existen, el registro
--     afectado y un detalle («avance de 40 a 50»).
--  7. Se evita que se repitan datos y que se guarde un avance fuera de 0-100.
--  8. Tabla evolucion_mensual: datos de la Gráfica 2B, editables por los administradores.
--
-- Contraseñas de ejemplo: los 5 usuarios originales conservan las suyas; super / super2026.
-- =====================================================================================
CREATE DATABASE IF NOT EXISTS sistema_helvetas CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE sistema_helvetas;
SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS roles (
    id_rol INT PRIMARY KEY AUTO_INCREMENT,
    nombre_rol VARCHAR(40) NOT NULL UNIQUE,
    creado_en DATETIME DEFAULT CURRENT_TIMESTAMP,
    actualizado_en DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS usuarios (
    id_usuario INT PRIMARY KEY AUTO_INCREMENT,
    ci VARCHAR(9) NOT NULL UNIQUE,
    nombre VARCHAR(100) NOT NULL,
    usuario VARCHAR(50) NOT NULL UNIQUE,
    correo VARCHAR(100) NOT NULL UNIQUE,
    contrasena VARCHAR(100) NOT NULL,
    id_rol INT NOT NULL,
    estado BOOLEAN NOT NULL DEFAULT TRUE,
    foto MEDIUMTEXT NULL,
    creado_en DATETIME DEFAULT CURRENT_TIMESTAMP,
    actualizado_en DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (id_rol) REFERENCES roles(id_rol)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS municipios (
    id_municipio INT PRIMARY KEY AUTO_INCREMENT,
    nombre_municipio VARCHAR(80) NOT NULL,
    departamento VARCHAR(50) NOT NULL,
    creado_en DATETIME DEFAULT CURRENT_TIMESTAMP,
    actualizado_en DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE (nombre_municipio, departamento)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS proyectos (
    id_proyecto INT PRIMARY KEY AUTO_INCREMENT,
    nombre_proyecto VARCHAR(150) NOT NULL,
    tamano ENUM('pequeno', 'mediano', 'grande') NOT NULL,
    presupuesto INT NOT NULL,
    fecha_inicio DATETIME NOT NULL,
    fecha_fin DATETIME NOT NULL,
    avance_porcentaje DECIMAL(5,2) NOT NULL,
    estado ENUM('En riesgo', 'En ejecucion', 'Al dia', 'Terminado') NOT NULL,
    id_municipio INT NOT NULL,
    id_usuario INT NOT NULL,
    creado_en DATETIME DEFAULT CURRENT_TIMESTAMP,
    actualizado_en DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (id_municipio) REFERENCES municipios(id_municipio),
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario),
    CHECK (avance_porcentaje >= 0 AND avance_porcentaje <= 100),
    CHECK (presupuesto >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS actividades (
    id_actividad INT PRIMARY KEY AUTO_INCREMENT,
    nombre_actividad VARCHAR(150) NOT NULL,
    fecha_planificada DATETIME NOT NULL,
    avance_porcentaje DECIMAL(5,2) NOT NULL DEFAULT 0.00,
    estado ENUM('No iniciada', 'En proceso', 'Retrasada', 'Completada') NOT NULL DEFAULT 'No iniciada',
    id_proyecto INT NOT NULL,
    id_usuario INT NOT NULL,
    creado_en DATETIME DEFAULT CURRENT_TIMESTAMP,
    actualizado_en DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (id_proyecto) REFERENCES proyectos(id_proyecto),
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario),
    CHECK (avance_porcentaje >= 0 AND avance_porcentaje <= 100)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS seguimientos (
    id_seguimiento INT PRIMARY KEY AUTO_INCREMENT,
    fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    avance_registrado DECIMAL(5,2) NOT NULL,
    observacion TEXT NOT NULL,
    id_proyecto INT NOT NULL,
    id_usuario INT NOT NULL,
    creado_en DATETIME DEFAULT CURRENT_TIMESTAMP,
    actualizado_en DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (id_proyecto) REFERENCES proyectos(id_proyecto),
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario),
    CHECK (avance_registrado >= 0 AND avance_registrado <= 100)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Bitácora: id_usuario puede ser NULL (intento con un usuario que no existe); en ese caso
-- el nombre que escribieron queda en usuario_intentado.
CREATE TABLE IF NOT EXISTS auditoria (
    id_auditoria INT PRIMARY KEY AUTO_INCREMENT,
    fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    id_usuario INT NULL,
    usuario_intentado VARCHAR(50) NULL,
    accion VARCHAR(100) NOT NULL,
    tabla_afectada VARCHAR(50) NOT NULL,
    id_registro INT NULL,
    detalle VARCHAR(255) NULL,
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Evolución mensual del avance (la usa la «Gráfica 2B» de la página de entrada y de Reportes).
-- Los administradores la cambian desde el programa (Reportes > Evolución mensual).
CREATE TABLE IF NOT EXISTS evolucion_mensual (
    id_evolucion INT PRIMARY KEY AUTO_INCREMENT,
    serie VARCHAR(60) NOT NULL,
    mes DATE NOT NULL,
    avance_acumulado DECIMAL(5,2) NOT NULL,
    incremento DECIMAL(5,2) NOT NULL,
    actualizado_por INT NULL,
    actualizado_en DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE (serie, mes),
    FOREIGN KEY (actualizado_por) REFERENCES usuarios(id_usuario) ON DELETE SET NULL,
    CHECK (avance_acumulado >= 0 AND avance_acumulado <= 100)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ---------------------------------------------------------------- ACTUALIZAR UNA BASE ANTERIOR
-- Si ya habías importado BD_3_dic.sql, las tablas ya existen y arriba no se cambian.
-- Estas instrucciones las ponen al día (agregan lo que falta y no tocan tus datos).
-- Se pueden ejecutar muchas veces: si algo ya está, no hace nada.
-- MIGRACION-INICIO
SET @sql = IF((SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE()
               AND TABLE_NAME = 'usuarios' AND COLUMN_NAME = 'foto') = 0,
              'ALTER TABLE usuarios ADD COLUMN foto MEDIUMTEXT NULL', 'SELECT 1');
PREPARE paso FROM @sql; EXECUTE paso; DEALLOCATE PREPARE paso;

SET @sql = IF((SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE()
               AND TABLE_NAME = 'auditoria' AND COLUMN_NAME = 'usuario_intentado') = 0,
              'ALTER TABLE auditoria ADD COLUMN usuario_intentado VARCHAR(50) NULL', 'SELECT 1');
PREPARE paso FROM @sql; EXECUTE paso; DEALLOCATE PREPARE paso;

SET @sql = IF((SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE()
               AND TABLE_NAME = 'auditoria' AND COLUMN_NAME = 'id_registro') = 0,
              'ALTER TABLE auditoria ADD COLUMN id_registro INT NULL', 'SELECT 1');
PREPARE paso FROM @sql; EXECUTE paso; DEALLOCATE PREPARE paso;

SET @sql = IF((SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE()
               AND TABLE_NAME = 'auditoria' AND COLUMN_NAME = 'detalle') = 0,
              'ALTER TABLE auditoria ADD COLUMN detalle VARCHAR(255) NULL', 'SELECT 1');
PREPARE paso FROM @sql; EXECUTE paso; DEALLOCATE PREPARE paso;

ALTER TABLE auditoria MODIFY id_usuario INT NULL;
ALTER TABLE proyectos MODIFY fecha_inicio DATETIME NOT NULL, MODIFY fecha_fin DATETIME NOT NULL;
ALTER TABLE actividades MODIFY fecha_planificada DATETIME NOT NULL;
ALTER TABLE seguimientos MODIFY fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE usuarios CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
ALTER TABLE municipios CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
ALTER TABLE proyectos CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
ALTER TABLE actividades CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
ALTER TABLE seguimientos CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
ALTER TABLE auditoria CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
ALTER TABLE roles CONVERT TO CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
-- MIGRACION-FIN

-- ------------------------------------------------------------------ datos de ejemplo
-- Cada fila se inserta solo si todavía no existe, así que importar de nuevo no duplica nada.
INSERT IGNORE INTO roles (nombre_rol) VALUES
('Administrador'), ('Coordinador Nacional'), ('Responsable de Seguimiento'),
('Responsable de Actividad'), ('Auditor Externo'), ('Super Administrador');

INSERT IGNORE INTO usuarios (ci, nombre, usuario, correo, contrasena, id_rol, estado)
SELECT '106842195', 'Diego Yujra', 'dyujra', 'dyujra@helvetas.org.bo', '$2b$12$sUkszvJeARPtnBvHHs4yD.ZJgrhoFoj2jetJ70TBF10oQWAS26gD6',
       (SELECT id_rol FROM roles WHERE nombre_rol = 'Administrador'), TRUE;
INSERT IGNORE INTO usuarios (ci, nombre, usuario, correo, contrasena, id_rol, estado)
SELECT '108391047', 'Samuel Nina', 'snina', 'snina@helvetas.org.bo', '$2b$12$4b95TDG.3TGY9eYC.LmnQ.Bn4rVTTNBVT2ZGBMUU5rA/.ivkLYM26',
       (SELECT id_rol FROM roles WHERE nombre_rol = 'Coordinador Nacional'), TRUE;
INSERT IGNORE INTO usuarios (ci, nombre, usuario, correo, contrasena, id_rol, estado)
SELECT '107154928', 'Johan Guarachi', 'jguarachi', 'jguarachi@helvetas.org.bo', '$2b$12$j.SagazWhIbZUcSuhItGeOQde17LvycS.Nvmlp005IbfRcJkI9QeK',
       (SELECT id_rol FROM roles WHERE nombre_rol = 'Responsable de Seguimiento'), TRUE;
INSERT IGNORE INTO usuarios (ci, nombre, usuario, correo, contrasena, id_rol, estado)
SELECT '109203841', 'Jhonatan Mamani', 'jmamani', 'jmamani@helvetas.org.bo', '$2b$12$4WQWYdpQAjCA9zMZYNyGbeI5RLXyM/j2JEW9W4yFBedqLxiseinoa',
       (SELECT id_rol FROM roles WHERE nombre_rol = 'Responsable de Actividad'), TRUE;
INSERT IGNORE INTO usuarios (ci, nombre, usuario, correo, contrasena, id_rol, estado)
SELECT '105482910', 'Carlos Vargas', 'cvargas', 'cvargas@helvetas.org.bo', '$2b$12$Tqr154WubqCNQBMMA735m0Fhe1W5dT4Wys85wqDNGaA0/swAjazFm',
       (SELECT id_rol FROM roles WHERE nombre_rol = 'Auditor Externo'), TRUE;
INSERT IGNORE INTO usuarios (ci, nombre, usuario, correo, contrasena, id_rol, estado)
SELECT '100000001', 'Administrador General', 'super', 'super@helvetas.org.bo', 'sha256$9a0ee89e00a006877eca0c28eebeb38aa301469b9cce8012b6ee04b13079a7e8',
       (SELECT id_rol FROM roles WHERE nombre_rol = 'Super Administrador'), TRUE;

INSERT INTO municipios (nombre_municipio, departamento)
SELECT 'Achacachi', 'La Paz'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM municipios WHERE nombre_municipio = 'Achacachi' AND departamento = 'La Paz');
INSERT INTO municipios (nombre_municipio, departamento)
SELECT 'Tapacarí', 'Cochabamba'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM municipios WHERE nombre_municipio = 'Tapacarí' AND departamento = 'Cochabamba');
INSERT INTO municipios (nombre_municipio, departamento)
SELECT 'Toro Toro', 'Potosí'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM municipios WHERE nombre_municipio = 'Toro Toro' AND departamento = 'Potosí');
INSERT INTO municipios (nombre_municipio, departamento)
SELECT 'Monteagudo', 'Chuquisaca'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM municipios WHERE nombre_municipio = 'Monteagudo' AND departamento = 'Chuquisaca');
INSERT INTO municipios (nombre_municipio, departamento)
SELECT 'Padcaya', 'Tarija'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM municipios WHERE nombre_municipio = 'Padcaya' AND departamento = 'Tarija');

INSERT INTO proyectos (nombre_proyecto, tamano, presupuesto, fecha_inicio, fecha_fin, avance_porcentaje, estado, id_municipio, id_usuario)
SELECT 'Proyecto Biocultura y Cambio Climático (PBCC)', 'grande', 480000, '2025-03-01 08:00:00', '2026-10-30 18:00:00', 100.00, 'Terminado',
       (SELECT id_municipio FROM municipios WHERE nombre_municipio = 'Achacachi'), (SELECT id_usuario FROM usuarios WHERE usuario = 'snina')
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM proyectos WHERE nombre_proyecto = 'Proyecto Biocultura y Cambio Climático (PBCC)');
INSERT INTO proyectos (nombre_proyecto, tamano, presupuesto, fecha_inicio, fecha_fin, avance_porcentaje, estado, id_municipio, id_usuario)
SELECT 'Proyecto Mercados Inclusivos', 'grande', 390000, '2026-02-15 08:00:00', '2026-12-20 18:00:00', 76.00, 'Al dia',
       (SELECT id_municipio FROM municipios WHERE nombre_municipio = 'Tapacarí'), (SELECT id_usuario FROM usuarios WHERE usuario = 'snina')
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM proyectos WHERE nombre_proyecto = 'Proyecto Mercados Inclusivos');
INSERT INTO proyectos (nombre_proyecto, tamano, presupuesto, fecha_inicio, fecha_fin, avance_porcentaje, estado, id_municipio, id_usuario)
SELECT 'Proyecto Reducción del Riesgo de Desastres (PRRD)', 'mediano', 250000, '2026-03-01 08:00:00', '2026-11-30 18:00:00', 40.00, 'En riesgo',
       (SELECT id_municipio FROM municipios WHERE nombre_municipio = 'Toro Toro'), (SELECT id_usuario FROM usuarios WHERE usuario = 'snina')
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM proyectos WHERE nombre_proyecto = 'Proyecto Reducción del Riesgo de Desastres (PRRD)');
INSERT INTO proyectos (nombre_proyecto, tamano, presupuesto, fecha_inicio, fecha_fin, avance_porcentaje, estado, id_municipio, id_usuario)
SELECT 'Proyecto Formación Técnica Profesional (FTP)', 'mediano', 210000, '2026-04-01 08:00:00', '2026-12-15 18:00:00', 68.00, 'En ejecucion',
       (SELECT id_municipio FROM municipios WHERE nombre_municipio = 'Monteagudo'), (SELECT id_usuario FROM usuarios WHERE usuario = 'snina')
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM proyectos WHERE nombre_proyecto = 'Proyecto Formación Técnica Profesional (FTP)');
INSERT INTO proyectos (nombre_proyecto, tamano, presupuesto, fecha_inicio, fecha_fin, avance_porcentaje, estado, id_municipio, id_usuario)
SELECT 'Proyecto Gestión Integral del Agua (GIA)', 'grande', 420000, '2026-02-01 08:00:00', '2026-12-31 18:00:00', 82.50, 'Al dia',
       (SELECT id_municipio FROM municipios WHERE nombre_municipio = 'Padcaya'), (SELECT id_usuario FROM usuarios WHERE usuario = 'snina')
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM proyectos WHERE nombre_proyecto = 'Proyecto Gestión Integral del Agua (GIA)');

INSERT INTO actividades (nombre_actividad, fecha_planificada, avance_porcentaje, estado, id_proyecto, id_usuario)
SELECT 'Recuperación de sistemas ancestrales de cosecha de agua', '2026-06-15 10:00:00', 100.00, 'Completada', (SELECT id_proyecto FROM proyectos WHERE nombre_proyecto = 'Proyecto Biocultura y Cambio Climático (PBCC)'), (SELECT id_usuario FROM usuarios WHERE usuario = 'jmamani')
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM actividades WHERE nombre_actividad = 'Recuperación de sistemas ancestrales de cosecha de agua');
INSERT INTO actividades (nombre_actividad, fecha_planificada, avance_porcentaje, estado, id_proyecto, id_usuario)
SELECT 'Rueda de negocios con asociaciones agroecológicas', '2026-08-25 14:00:00', 100.00, 'Completada', (SELECT id_proyecto FROM proyectos WHERE nombre_proyecto = 'Proyecto Mercados Inclusivos'), (SELECT id_usuario FROM usuarios WHERE usuario = 'jmamani')
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM actividades WHERE nombre_actividad = 'Rueda de negocios con asociaciones agroecológicas');
INSERT INTO actividades (nombre_actividad, fecha_planificada, avance_porcentaje, estado, id_proyecto, id_usuario)
SELECT 'Instalación de sistemas de alerta temprana comunitaria', '2026-10-10 09:00:00', 35.00, 'Retrasada', (SELECT id_proyecto FROM proyectos WHERE nombre_proyecto = 'Proyecto Reducción del Riesgo de Desastres (PRRD)'), (SELECT id_usuario FROM usuarios WHERE usuario = 'jmamani')
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM actividades WHERE nombre_actividad = 'Instalación de sistemas de alerta temprana comunitaria');
INSERT INTO actividades (nombre_actividad, fecha_planificada, avance_porcentaje, estado, id_proyecto, id_usuario)
SELECT 'Equipamiento de talleres de formación técnica agropecuaria', '2026-11-15 11:00:00', 70.00, 'En proceso', (SELECT id_proyecto FROM proyectos WHERE nombre_proyecto = 'Proyecto Formación Técnica Profesional (FTP)'), (SELECT id_usuario FROM usuarios WHERE usuario = 'jmamani')
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM actividades WHERE nombre_actividad = 'Equipamiento de talleres de formación técnica agropecuaria');
INSERT INTO actividades (nombre_actividad, fecha_planificada, avance_porcentaje, estado, id_proyecto, id_usuario)
SELECT 'Protección y cercado de fuentes hídricas en cuenca alta', '2026-11-18 08:30:00', 75.00, 'En proceso', (SELECT id_proyecto FROM proyectos WHERE nombre_proyecto = 'Proyecto Gestión Integral del Agua (GIA)'), (SELECT id_usuario FROM usuarios WHERE usuario = 'jmamani')
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM actividades WHERE nombre_actividad = 'Protección y cercado de fuentes hídricas en cuenca alta');

INSERT INTO seguimientos (avance_registrado, observacion, id_proyecto, id_usuario)
SELECT 100.00, 'Cierre exitoso del PBCC en Achacachi; transferencia completada al gobierno municipal.', (SELECT id_proyecto FROM proyectos WHERE nombre_proyecto = 'Proyecto Biocultura y Cambio Climático (PBCC)'), (SELECT id_usuario FROM usuarios WHERE usuario = 'jguarachi')
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM seguimientos WHERE observacion = 'Cierre exitoso del PBCC en Achacachi; transferencia completada al gobierno municipal.');
INSERT INTO seguimientos (avance_registrado, observacion, id_proyecto, id_usuario)
SELECT 76.00, 'Productores de Tapacarí consolidaron acuerdos comerciales con mercados de Cochabamba.', (SELECT id_proyecto FROM proyectos WHERE nombre_proyecto = 'Proyecto Mercados Inclusivos'), (SELECT id_usuario FROM usuarios WHERE usuario = 'jguarachi')
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM seguimientos WHERE observacion = 'Productores de Tapacarí consolidaron acuerdos comerciales con mercados de Cochabamba.');
INSERT INTO seguimientos (avance_registrado, observacion, id_proyecto, id_usuario)
SELECT 40.00, 'Retraso en adquisición de pluviómetros y sensores; proyecto clasificado en estado En riesgo.', (SELECT id_proyecto FROM proyectos WHERE nombre_proyecto = 'Proyecto Reducción del Riesgo de Desastres (PRRD)'), (SELECT id_usuario FROM usuarios WHERE usuario = 'jguarachi')
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM seguimientos WHERE observacion = 'Retraso en adquisición de pluviómetros y sensores; proyecto clasificado en estado En riesgo.');
INSERT INTO seguimientos (avance_registrado, observacion, id_proyecto, id_usuario)
SELECT 68.00, 'Módulos teóricos concluidos en Monteagudo; inicia fase de prácticas productivas.', (SELECT id_proyecto FROM proyectos WHERE nombre_proyecto = 'Proyecto Formación Técnica Profesional (FTP)'), (SELECT id_usuario FROM usuarios WHERE usuario = 'jguarachi')
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM seguimientos WHERE observacion = 'Módulos teóricos concluidos en Monteagudo; inicia fase de prácticas productivas.');
INSERT INTO seguimientos (avance_registrado, observacion, id_proyecto, id_usuario)
SELECT 82.50, 'Avance conforme a cronograma en Padcaya; 4 de 5 vertientes ya cuentan con cercado perimetral.', (SELECT id_proyecto FROM proyectos WHERE nombre_proyecto = 'Proyecto Gestión Integral del Agua (GIA)'), (SELECT id_usuario FROM usuarios WHERE usuario = 'jguarachi')
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM seguimientos WHERE observacion = 'Avance conforme a cronograma en Padcaya; 4 de 5 vertientes ya cuentan con cercado perimetral.');

-- Datos de la gráfica (valores tomados de la Gráfica 2B). Si ya existen no se repiten.
INSERT IGNORE INTO evolucion_mensual (serie, mes, avance_acumulado, incremento) VALUES
('PBCC (La Paz)', '2025-12-01', 78.00, 3.00),
('PBCC (La Paz)', '2026-01-01', 81.00, 3.00),
('PBCC (La Paz)', '2026-02-01', 83.50, 2.50),
('PBCC (La Paz)', '2026-03-01', 86.00, 2.50),
('PBCC (La Paz)', '2026-04-01', 88.50, 3.00),
('PBCC (La Paz)', '2026-05-01', 91.00, 3.00),
('PBCC (La Paz)', '2026-06-01', 94.00, 2.50),
('PBCC (La Paz)', '2026-07-01', 96.50, 2.00),
('PBCC (La Paz)', '2026-08-01', 98.00, 1.50),
('PBCC (La Paz)', '2026-09-01', 99.00, 1.00),
('PBCC (La Paz)', '2026-10-01', 100.00, 1.00),
('PBCC (La Paz)', '2026-11-01', 100.00, 0.00),
('PADER (Santa Cruz)', '2025-12-01', 76.00, 3.50),
('PADER (Santa Cruz)', '2026-01-01', 79.50, 3.50),
('PADER (Santa Cruz)', '2026-02-01', 82.00, 2.50),
('PADER (Santa Cruz)', '2026-03-01', 85.00, 2.50),
('PADER (Santa Cruz)', '2026-04-01', 88.50, 3.50),
('PADER (Santa Cruz)', '2026-05-01', 91.50, 3.00),
('PADER (Santa Cruz)', '2026-06-01', 94.50, 2.50),
('PADER (Santa Cruz)', '2026-07-01', 96.00, 2.00),
('PADER (Santa Cruz)', '2026-08-01', 97.50, 1.50),
('PADER (Santa Cruz)', '2026-09-01', 99.00, 1.50),
('PADER (Santa Cruz)', '2026-10-01', 100.00, 1.00),
('PADER (Santa Cruz)', '2026-11-01', 100.00, 0.00),
('GIA (Tarija)', '2025-12-01', 52.00, 3.00),
('GIA (Tarija)', '2026-01-01', 54.00, 3.00),
('GIA (Tarija)', '2026-02-01', 55.50, 2.50),
('GIA (Tarija)', '2026-03-01', 58.00, 3.00),
('GIA (Tarija)', '2026-04-01', 62.00, 4.00),
('GIA (Tarija)', '2026-05-01', 66.00, 4.00),
('GIA (Tarija)', '2026-06-01', 69.50, 3.50),
('GIA (Tarija)', '2026-07-01', 73.00, 3.50),
('GIA (Tarija)', '2026-08-01', 76.00, 3.00),
('GIA (Tarija)', '2026-09-01', 78.50, 2.50),
('GIA (Tarija)', '2026-10-01', 80.50, 2.00),
('GIA (Tarija)', '2026-11-01', 82.50, 2.00),
('Mercados Inc. (Cbba.)', '2025-12-01', 48.00, 3.00),
('Mercados Inc. (Cbba.)', '2026-01-01', 50.00, 2.00),
('Mercados Inc. (Cbba.)', '2026-02-01', 51.50, 1.50),
('Mercados Inc. (Cbba.)', '2026-03-01', 54.50, 2.80),
('Mercados Inc. (Cbba.)', '2026-04-01', 58.00, 4.00),
('Mercados Inc. (Cbba.)', '2026-05-01', 61.50, 3.50),
('Mercados Inc. (Cbba.)', '2026-06-01', 64.50, 3.00),
('Mercados Inc. (Cbba.)', '2026-07-01', 67.50, 3.00),
('Mercados Inc. (Cbba.)', '2026-08-01', 70.00, 2.50),
('Mercados Inc. (Cbba.)', '2026-09-01', 72.50, 2.50),
('Mercados Inc. (Cbba.)', '2026-10-01', 74.20, 1.70),
('Mercados Inc. (Cbba.)', '2026-11-01', 76.00, 1.70),
('FTP (Chuquisaca)', '2025-12-01', 42.00, 2.50),
('FTP (Chuquisaca)', '2026-01-01', 43.50, 1.50),
('FTP (Chuquisaca)', '2026-02-01', 44.50, 1.00),
('FTP (Chuquisaca)', '2026-03-01', 47.00, 2.50),
('FTP (Chuquisaca)', '2026-04-01', 50.50, 3.50),
('FTP (Chuquisaca)', '2026-05-01', 54.00, 3.50),
('FTP (Chuquisaca)', '2026-06-01', 57.00, 3.00),
('FTP (Chuquisaca)', '2026-07-01', 60.00, 3.00),
('FTP (Chuquisaca)', '2026-08-01', 62.50, 2.50),
('FTP (Chuquisaca)', '2026-09-01', 64.50, 2.00),
('FTP (Chuquisaca)', '2026-10-01', 66.20, 1.70),
('FTP (Chuquisaca)', '2026-11-01', 68.00, 1.80),
('PRRD (Potosí)', '2025-12-01', 26.00, 1.50),
('PRRD (Potosí)', '2026-01-01', 27.00, 1.00),
('PRRD (Potosí)', '2026-02-01', 27.20, 0.20),
('PRRD (Potosí)', '2026-03-01', 28.00, 0.80),
('PRRD (Potosí)', '2026-04-01', 29.50, 1.50),
('PRRD (Potosí)', '2026-05-01', 31.50, 2.00),
('PRRD (Potosí)', '2026-06-01', 33.50, 2.00),
('PRRD (Potosí)', '2026-07-01', 35.00, 1.50),
('PRRD (Potosí)', '2026-08-01', 36.50, 1.50),
('PRRD (Potosí)', '2026-09-01', 37.80, 1.30),
('PRRD (Potosí)', '2026-10-01', 39.00, 1.20),
('PRRD (Potosí)', '2026-11-01', 40.00, 1.00);
