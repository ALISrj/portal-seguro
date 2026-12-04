CREATE TABLE IF NOT EXISTS usuarios (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario           TEXT NOT NULL UNIQUE,
    nombre            TEXT NOT NULL,
    correo            TEXT NOT NULL,
    clave             TEXT NOT NULL,                 -- hash scrypt con sal, nunca texto plano
    rol               TEXT NOT NULL CHECK (rol IN ('administrador', 'docente', 'estudiante')),
    activo            INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    intentos_fallidos INTEGER NOT NULL DEFAULT 0,
    bloqueado_hasta   REAL NOT NULL DEFAULT 0        -- epoch; 0 = sin bloqueo
);

CREATE TABLE IF NOT EXISTS notas (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    estudiante_id INTEGER NOT NULL REFERENCES usuarios(id),
    materia       TEXT NOT NULL,
    nota          REAL NOT NULL CHECK (nota BETWEEN 0 AND 10)
);

-- Sesiones del lado del servidor: la cookie solo lleva un token aleatorio
CREATE TABLE IF NOT EXISTS sesiones (
    token_hash TEXT PRIMARY KEY,                     -- SHA-256 del token; el token no se guarda
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
    creada     REAL NOT NULL,
    ultima     REAL NOT NULL,
    ip         TEXT
);

CREATE TABLE IF NOT EXISTS auditoria (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha     TEXT NOT NULL,
    usuario   TEXT,
    ip        TEXT,
    evento    TEXT NOT NULL,
    resultado TEXT NOT NULL,
    detalle   TEXT
);
