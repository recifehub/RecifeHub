import os
import base64
import binascii
import re
from functools import wraps
from urllib.parse import urlparse
from flask import Flask, g, jsonify, request, session
from sqlalchemy import text
from flask_cors import CORS
from werkzeug.security import generate_password_hash
from werkzeug.security import check_password_hash
from database import db, conectar_banco
from models import ProjetoPublicado, Usuario


app = Flask(__name__)

app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY")
if not app.config["SECRET_KEY"]:
    raise RuntimeError("FLASK_SECRET_KEY não foi configurada.")

CORS(app, origins=[
    "http://127.0.0.1:5500",
    "http://localhost:5500",
    "https://recifehub.github.io"
], supports_credentials=True)
app.config["SESSION_COOKIE_SECURE"] = os.getenv("FLASK_ENV") == "production"

app.config["SESSION_COOKIE_SAMESITE"] = (
    "None" if os.getenv("FLASK_ENV") == "production" else "Lax"
)
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024

conectar_banco(app)

AREAS_PROJETO = {
    "Tecnologia e Inovação",
    "Educação",
    "Saúde",
    "Meio Ambiente",
    "Cultura e Artes",
    "Desenvolvimento Social",
    "Ciência e Pesquisa",
    "Economia e Empreendedorismo",
    "Mobilidade Urbana",
    "Agricultura e Alimentação",
    "Outros"
}
STATUS_PROJETO = {"Fase Inicial", "Pronto"}
MAX_FOTO_BYTES = 2 * 1024 * 1024


def exigir_usuario_autenticado(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        usuario_id = session.get("usuario_id")
        if not usuario_id:
            return jsonify({"erro": "Faça login para continuar."}), 401

        usuario = db.session.get(Usuario, usuario_id)
        if usuario is None:
            session.clear()
            return jsonify({"erro": "A sessão não é mais válida."}), 401

        g.usuario_autenticado = usuario
        return view(*args, **kwargs)

    return wrapped


def serializar_projeto(projeto):
    return {
        "id": projeto.id,
        "ownerId": projeto.usuario_id,
        "name": projeto.nome,
        "description": projeto.descricao,
        "area": projeto.area,
        "status": projeto.status,
        "participants": projeto.participantes,
        "organization": projeto.organizacao,
        "city": projeto.cidade,
        "state": projeto.estado,
        "contactEmail": projeto.contato_email,
        "contactGithub": projeto.contato_github,
        "contactLinkedin": projeto.contato_linkedin,
        "photo": projeto.foto
    }


def validar_dados_projeto(dados, foto_existente=None):
    if not isinstance(dados, dict):
        return None, "Envie os dados do projeto em formato JSON."

    campos = {
        "name": (150, True),
        "description": (1200, True),
        "area": (100, True),
        "status": (30, True),
        "participants": (300, True),
        "organization": (150, False),
        "city": (100, True),
        "state": (50, True),
        "contactEmail": (254, False),
        "contactGithub": (300, False),
        "contactLinkedin": (300, False)
    }
    valores = {}
    for campo, (limite, obrigatorio) in campos.items():
        valor = dados.get(campo, "")
        if not isinstance(valor, str):
            return None, f"O campo {campo} deve ser um texto."
        valor = valor.strip()
        if obrigatorio and not valor:
            return None, "Preencha todos os campos obrigatórios."
        if len(valor) > limite:
            return None, f"O campo {campo} excede o limite de {limite} caracteres."
        valores[campo] = valor

    if valores["area"] not in AREAS_PROJETO:
        return None, "Área de conhecimento inválida."
    if valores["status"] not in STATUS_PROJETO:
        return None, "Status do projeto inválido."

    if not any(valores[campo] for campo in (
        "contactEmail",
        "contactGithub",
        "contactLinkedin"
    )):
        return None, "Informe pelo menos um contato para contribuições."
    if valores["contactEmail"] and not re.fullmatch(
        r"[^\s@]+@[^\s@]+\.[^\s@]+",
        valores["contactEmail"]
    ):
        return None, "Informe um e-mail de contato válido."

    for campo, dominio in (
        ("contactGithub", {"github.com", "www.github.com"}),
        ("contactLinkedin", {"linkedin.com", "www.linkedin.com"})
    ):
        valor = valores[campo]
        if not valor:
            continue
        try:
            parsed_url = urlparse(valor)
        except ValueError:
            return None, f"Informe uma URL válida para {campo}."
        if parsed_url.scheme != "https" or parsed_url.hostname not in dominio:
            return None, f"Informe uma URL válida para {campo}."

    foto = dados.get("photo", foto_existente)
    if not isinstance(foto, str):
        return None, "Envie uma imagem válida para o projeto."

    imagem = re.fullmatch(
        r"data:image/(png|jpeg|webp);base64,([A-Za-z0-9+/]*={0,2})",
        foto
    )
    if not imagem:
        return None, "A imagem deve ser PNG, JPEG ou WebP em formato válido."

    try:
        bytes_foto = base64.b64decode(imagem.group(2), validate=True)
    except (binascii.Error, ValueError):
        return None, "Os dados da imagem são inválidos."
    if not bytes_foto or len(bytes_foto) > MAX_FOTO_BYTES:
        return None, "A imagem deve ter no máximo 2 MB."

    dados_validos = {
        "nome": valores["name"],
        "descricao": valores["description"],
        "area": valores["area"],
        "status": valores["status"],
        "participantes": valores["participants"],
        "organizacao": valores["organization"],
        "cidade": valores["city"],
        "estado": valores["state"],
        "contato_email": valores["contactEmail"],
        "contato_github": valores["contactGithub"],
        "contato_linkedin": valores["contactLinkedin"],
        "foto": foto
    }
    return dados_validos, None


@app.errorhandler(413)
def request_too_large(_error):
    return jsonify({"erro": "A solicitação excede o tamanho permitido."}), 413


@app.route("/testar-conexao")
def testar_conexao():
    try:
        with db.engine.connect() as conexao:
            conexao.execute(text("SELECT 1"))

        return jsonify({
            "mensagem": "Conexão com PostgreSQL realizada com sucesso!"
        })

    except Exception:
        app.logger.exception("Erro ao conectar ao banco")

        return jsonify({
            "erro": "Não foi possível conectar ao banco."
        }), 500


@app.route("/testar-usuarios")
def testar_usuarios():
    try:
        quantidade = Usuario.query.count()

        return jsonify({
            "mensagem": "Consulta realizada com sucesso!",
            "total_usuarios": quantidade
        })

    except Exception:
        app.logger.exception("Erro ao consultar usuarios")

        return jsonify({
            "erro": "Não foi possível consultar os usuários."
        }), 500

@app.route("/api/cadastro", methods=["POST"])
def cadastrar_usuario():

    dados = request.get_json()
    if not isinstance(dados, dict):
        return jsonify({"erro": "Envie os dados de cadastro em formato JSON."}), 400

    nome_completo = dados.get("nome_completo", "").strip()
    nome_usuario = dados.get("nome_usuario", "").strip()
    email = dados.get("email", "").strip().lower()
    senha = dados.get("senha", "")
    tipo_usuario = dados.get("tipo_usuario", "")
    area_conhecimento = dados.get("area_conhecimento", "").strip()

    # Verifica se todos os campos foram preenchidos
    if not all([nome_completo, nome_usuario, email, senha, tipo_usuario, area_conhecimento]):
        return jsonify({"erro": "Preencha todos os campos."}), 400

    if len(senha) < 6:
        return jsonify({"erro": "A senha deve ter pelo menos 6 caracteres."}), 400

    tipos_validos = ["pessoa", "estudante", "pesquisador", "instituicao"]

    if tipo_usuario not in tipos_validos:
        return jsonify({"erro": "Tipo de usuário inválido."}), 400

    areas_validas = [
        "Tecnologia e Inovação",
        "Educação",
        "Saúde",
        "Meio Ambiente",
        "Cultura e Artes",
        "Desenvolvimento Social",
        "Ciência e Pesquisa",
        "Economia e Empreendedorismo",
        "Mobilidade Urbana",
        "Agricultura e Alimentação"
    ]

    if area_conhecimento not in areas_validas:
        return jsonify({"erro": "Área de conhecimento inválida."}), 400

    # Verifica se o usuário ou email já existem
    existente = Usuario.query.filter(
        (Usuario.email == email) |
        (Usuario.nome_usuario == nome_usuario)
    ).first()

    if existente:
        return jsonify({
            "erro": "E-mail ou nome de usuário já cadastrado."
        }), 409

    # Protege a senha utilizando hash
    senha_hash = generate_password_hash(senha)

    novo_usuario = Usuario(
        nome_completo=nome_completo,
        nome_usuario=nome_usuario,
        email=email,
        senha=senha_hash,
        tipo_usuario=tipo_usuario,
        area_conhecimento=area_conhecimento
    )

    try:
        db.session.add(novo_usuario)
        db.session.commit()

        return jsonify({
            "mensagem": "Usuário cadastrado com sucesso!"
        }), 201

    except Exception:
        db.session.rollback()
        app.logger.exception("Erro ao cadastrar usuário")

        return jsonify({
            "erro": "Erro interno ao cadastrar usuário."
        }), 500

@app.route("/api/login", methods=["POST"])
def login():

    dados = request.get_json()

    email = dados.get("email", "").strip().lower()
    senha = dados.get("senha", "")

    if not email or not senha:
        return jsonify({
            "erro": "Informe o e-mail e a senha."
        }), 400

    usuario = Usuario.query.filter_by(email=email).first()

    if usuario is None or not check_password_hash(usuario.senha, senha):
        return jsonify({
            "erro": "E-mail ou senha incorretos."
        }), 401

    session.clear()
    session["usuario_id"] = usuario.id

    return jsonify({
        "mensagem": "Login realizado com sucesso!",
        "usuario": {
            "id": usuario.id,
            "nome": usuario.nome_completo,
            "tipo": usuario.tipo_usuario
        }
    }), 200

@app.route("/api/sessao", methods=["GET"])
def verificar_sessao():

    usuario_id = session.get("usuario_id")

    if not usuario_id:
        return jsonify({
            "autenticado": False,
            "mensagem": "Usuário não está autenticado."
        }), 401

    usuario = db.session.get(Usuario, usuario_id)

    if usuario is None:
        session.clear()

        return jsonify({
            "autenticado": False,
            "mensagem": "Usuário não encontrado."
        }), 401

    return jsonify({
        "autenticado": True,
        "usuario": {
            "id": usuario.id,
            "nome": usuario.nome_completo,
            "email": usuario.email,
            "tipo": usuario.tipo_usuario
        }
    }), 200


@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"mensagem": "Sessão encerrada com sucesso."}), 200


@app.route("/api/projetos", methods=["GET"])
def listar_projetos():
    try:
        projetos = ProjetoPublicado.query.order_by(
            ProjetoPublicado.criado_em.desc(),
            ProjetoPublicado.id.desc()
        ).all()
        return jsonify({"projetos": [serializar_projeto(p) for p in projetos]}), 200
    except Exception:
        app.logger.exception("Erro ao listar projetos publicados")
        return jsonify({"erro": "Não foi possível carregar os projetos."}), 500


@app.route("/api/projetos/<int:projeto_id>", methods=["GET"])
def obter_projeto(projeto_id):
    try:
        projeto = db.session.get(ProjetoPublicado, projeto_id)
        if projeto is None:
            return jsonify({"erro": "Projeto não encontrado."}), 404
        return jsonify({"projeto": serializar_projeto(projeto)}), 200
    except Exception:
        app.logger.exception("Erro ao consultar projeto publicado")
        return jsonify({"erro": "Não foi possível carregar o projeto."}), 500


@app.route("/api/projetos", methods=["POST"])
@exigir_usuario_autenticado
def criar_projeto():
    dados_validos, erro = validar_dados_projeto(request.get_json(silent=True))
    if erro:
        return jsonify({"erro": erro}), 400

    projeto = ProjetoPublicado(
        usuario_id=g.usuario_autenticado.id,
        **dados_validos
    )
    try:
        db.session.add(projeto)
        db.session.commit()
        return jsonify({"projeto": serializar_projeto(projeto)}), 201
    except Exception:
        db.session.rollback()
        app.logger.exception("Erro ao cadastrar projeto publicado")
        return jsonify({"erro": "Não foi possível cadastrar o projeto."}), 500


@app.route("/api/projetos/<int:projeto_id>", methods=["PUT"])
@exigir_usuario_autenticado
def atualizar_projeto(projeto_id):
    projeto = db.session.get(ProjetoPublicado, projeto_id)
    if projeto is None:
        return jsonify({"erro": "Projeto não encontrado."}), 404
    if projeto.usuario_id != g.usuario_autenticado.id:
        return jsonify({"erro": "Você não tem permissão para editar este projeto."}), 403

    dados_validos, erro = validar_dados_projeto(
        request.get_json(silent=True),
        foto_existente=projeto.foto
    )
    if erro:
        return jsonify({"erro": erro}), 400

    for campo, valor in dados_validos.items():
        setattr(projeto, campo, valor)

    try:
        db.session.commit()
        return jsonify({"projeto": serializar_projeto(projeto)}), 200
    except Exception:
        db.session.rollback()
        app.logger.exception("Erro ao atualizar projeto publicado")
        return jsonify({"erro": "Não foi possível atualizar o projeto."}), 500


@app.route("/api/projetos/<int:projeto_id>", methods=["DELETE"])
@exigir_usuario_autenticado
def excluir_projeto(projeto_id):
    projeto = db.session.get(ProjetoPublicado, projeto_id)
    if projeto is None:
        return jsonify({"erro": "Projeto não encontrado."}), 404
    if projeto.usuario_id != g.usuario_autenticado.id:
        return jsonify({"erro": "Você não tem permissão para excluir este projeto."}), 403

    try:
        db.session.delete(projeto)
        db.session.commit()
        return jsonify({"mensagem": "Projeto excluído com sucesso."}), 200
    except Exception:
        db.session.rollback()
        app.logger.exception("Erro ao excluir projeto publicado")
        return jsonify({"erro": "Não foi possível excluir o projeto."}), 500


if __name__ == "__main__":
    app.run(debug=True)
