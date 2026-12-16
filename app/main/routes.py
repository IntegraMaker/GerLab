from flask import abort, current_app, jsonify, render_template, send_from_directory
from flask_login import login_required
from sqlalchemy import text

from app.extensions import db
from app.main import bp
from app.services import imagens


@bp.get("/")
@login_required
def inicio():
    # Área logada provisória: o dashboard (Issue #17) vai tomar este lugar.
    return render_template("inicio.html")


@bp.get("/saude")
def saude():
    """Confirma que a aplicação responde e que o banco está acessível."""
    try:
        db.session.execute(text("SELECT 1"))
    except Exception:
        return jsonify(status="erro", banco="indisponivel"), 503
    return jsonify(status="ok", banco="ok")


@bp.get("/imagens/<nome>")
@login_required
def imagem(nome):
    """Mostra uma imagem enviada (RF-012). Só para quem fez login; a pasta fica
    fora de app/static, então não há outro caminho para chegar ao arquivo."""
    if not imagens.nome_valido(nome):
        abort(404)
    resposta = send_from_directory(current_app.config["IMAGEM_DIR"], nome)
    resposta.headers["Cache-Control"] = "private, max-age=3600"   # nunca em cache compartilhado
    resposta.headers["X-Content-Type-Options"] = "nosniff"
    return resposta
