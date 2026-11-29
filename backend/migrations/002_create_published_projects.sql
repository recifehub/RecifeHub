CREATE TABLE IF NOT EXISTS projetos_publicados (
    id SERIAL PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    nome VARCHAR(150) NOT NULL,
    descricao TEXT NOT NULL,
    area VARCHAR(100) NOT NULL,
    status VARCHAR(30) NOT NULL,
    participantes VARCHAR(300) NOT NULL,
    organizacao VARCHAR(150) NOT NULL DEFAULT '',
    cidade VARCHAR(100) NOT NULL,
    estado VARCHAR(50) NOT NULL,
    contato_email VARCHAR(254) NOT NULL DEFAULT '',
    contato_github VARCHAR(300) NOT NULL DEFAULT '',
    contato_linkedin VARCHAR(300) NOT NULL DEFAULT '',
    foto TEXT NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_projetos_publicados_usuario_id
    ON projetos_publicados (usuario_id);

CREATE INDEX IF NOT EXISTS ix_projetos_publicados_criado_em
    ON projetos_publicados (criado_em DESC, id DESC);
