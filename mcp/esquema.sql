-- Esquema de b_leyes.db (copiado tal cual de la base en el servidor Debian).
-- Sirve para crear la base de prueba y para levantar la misma estructura en Cloudflare D1.

CREATE TABLE IF NOT EXISTS corridas (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    iniciada           TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    terminada          TEXT,
    leyes_procesadas   INTEGER DEFAULT 0,
    leyes_actualizadas INTEGER DEFAULT 0,
    articulos_cargados INTEGER DEFAULT 0,
    errores            INTEGER DEFAULT 0,
    estado             TEXT DEFAULT 'en_curso'
);

CREATE TABLE IF NOT EXISTS leyes (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    clave          TEXT NOT NULL UNIQUE,
    nombre         TEXT NOT NULL,
    ambito         TEXT NOT NULL,          -- Federal / Puebla
    materia        TEXT,
    fuente         TEXT NOT NULL,          -- Orden Juridico Poblano / Camara de Diputados
    url_fuente     TEXT NOT NULL,
    archivo        TEXT,
    sha256         TEXT,
    bytes          INTEGER,
    paginas        INTEGER,
    ultima_reforma TEXT,                   -- AAAA-MM-DD segun el propio PDF
    descargado_en  TEXT,
    cargado_en     TEXT,
    corrida_id     INTEGER REFERENCES corridas(id)
);

CREATE TABLE IF NOT EXISTS articulos (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    ley_id     INTEGER NOT NULL REFERENCES leyes(id) ON DELETE CASCADE,
    orden      INTEGER NOT NULL,           -- posicion dentro de la ley
    tipo       TEXT NOT NULL DEFAULT 'articulo',   -- articulo / transitorio
    numero     TEXT NOT NULL,              -- '14', '74 Bis', '1o.', 'Transitorios'
    numero_int INTEGER,                    -- 14 (para buscar "articulo 14")
    libro      TEXT,
    titulo     TEXT,
    capitulo   TEXT,
    seccion    TEXT,
    texto      TEXT NOT NULL,
    pagina     INTEGER,
    UNIQUE (ley_id, orden)
);

CREATE INDEX IF NOT EXISTS idx_art_ley_num ON articulos(ley_id, numero_int);

CREATE VIRTUAL TABLE IF NOT EXISTS articulos_fts USING fts5(
    numero, texto, content='articulos', content_rowid='id',
    tokenize='unicode61 remove_diacritics 2');

CREATE TRIGGER IF NOT EXISTS art_ai AFTER INSERT ON articulos BEGIN
    INSERT INTO articulos_fts(rowid, numero, texto) VALUES (new.id, new.numero, new.texto);
END;
CREATE TRIGGER IF NOT EXISTS art_ad AFTER DELETE ON articulos BEGIN
    INSERT INTO articulos_fts(articulos_fts, rowid, numero, texto)
    VALUES ('delete', old.id, old.numero, old.texto);
END;
CREATE TRIGGER IF NOT EXISTS art_au AFTER UPDATE ON articulos BEGIN
    INSERT INTO articulos_fts(articulos_fts, rowid, numero, texto)
    VALUES ('delete', old.id, old.numero, old.texto);
    INSERT INTO articulos_fts(rowid, numero, texto) VALUES (new.id, new.numero, new.texto);
END;

CREATE VIEW IF NOT EXISTS vista_articulos AS
SELECT l.clave, l.nombre AS ley, l.ambito, l.materia, l.ultima_reforma,
       a.tipo, a.numero, a.numero_int, a.libro, a.titulo, a.capitulo, a.seccion,
       a.texto, a.pagina, a.orden, a.id
FROM articulos a JOIN leyes l ON l.id = a.ley_id;
