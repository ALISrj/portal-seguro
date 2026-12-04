CREATE TABLE IF NOT EXISTS usuarios (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario TEXT NOT NULL UNIQUE,
    nombre  TEXT NOT NULL,
    correo  TEXT NOT NULL,
    clave   TEXT NOT NULL,
    rol     TEXT NOT NULL,
    activo  INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS notas (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    estudiante_id INTEGER NOT NULL REFERENCES usuarios(id),
    materia       TEXT NOT NULL,
    nota          REAL NOT NULL
);
