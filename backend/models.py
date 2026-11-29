from database import db
from sqlalchemy import func


# Tabela intermediária: projetos <-> empresas
projetos_empresas = db.Table(
    "projetos_empresas",

    db.Column(
        "projeto_id",
        db.Integer,
        db.ForeignKey("projetos.id"),
        primary_key=True
    ),

    db.Column(
        "empresa_id",
        db.Integer,
        db.ForeignKey("empresas.id"),
        primary_key=True
    )
)


# Tabela usuarios
class Usuario(db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    nome_usuario = db.Column(db.String(50), nullable=False)
    nome_completo = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), nullable=False)
    senha = db.Column(db.String(255), nullable=False)
    tipo_usuario = db.Column(db.String(30))
    area_conhecimento = db.Column(db.String(100), nullable=True)

    projetos = db.relationship("Projeto", back_populates="usuario")


# Tabela projetos
class Projeto(db.Model):
    __tablename__ = "projetos"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(150), nullable=False)
    fase_desenvolvimento = db.Column(db.String(30), nullable=False)

    usuario_id = db.Column(
        db.Integer,
        db.ForeignKey("usuarios.id"),
        nullable=False
    )

    usuario = db.relationship("Usuario", back_populates="projetos")

    empresas = db.relationship(
        "Empresa",
        secondary=projetos_empresas,
        back_populates="projetos"
    )


class ProjetoPublicado(db.Model):
    __tablename__ = "projetos_publicados"

    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(
        db.Integer,
        db.ForeignKey("usuarios.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    nome = db.Column(db.String(150), nullable=False)
    descricao = db.Column(db.Text, nullable=False)
    area = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(30), nullable=False)
    participantes = db.Column(db.String(300), nullable=False)
    organizacao = db.Column(db.String(150), nullable=False, default="")
    cidade = db.Column(db.String(100), nullable=False)
    estado = db.Column(db.String(50), nullable=False)
    contato_email = db.Column(db.String(254), nullable=False, default="")
    contato_github = db.Column(db.String(300), nullable=False, default="")
    contato_linkedin = db.Column(db.String(300), nullable=False, default="")
    foto = db.Column(db.Text, nullable=False)
    criado_em = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )
    atualizado_em = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now()
    )


# Tabela empresas
class Empresa(db.Model):
    __tablename__ = "empresas"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(150), nullable=False)
    cnpj = db.Column(db.String(18), unique=True)
    email = db.Column(db.String(150), nullable=False)
    descricao = db.Column(db.Text)

    projetos = db.relationship(
        "Projeto",
        secondary=projetos_empresas,
        back_populates="empresas"
    )