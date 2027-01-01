from flask import (abort, current_app, jsonify, make_response, render_template, request,
                   send_from_directory)
from flask_login import current_user, login_required
from sqlalchemy import text

from app.domain.permissoes import Acao, pode
from app.extensions import db
from app.main import bp
from app.models import StatusEquipamento
from app.models.equipamento import ROTULOS_STATUS
from app.services import dashboard, imagens, ocorrencias


@bp.app_template_filter("rotulo_status")
def rotulo_status(status):
    """StatusEquipamento → (texto, ícone, cor do Bootstrap), para os templates (RNF-005)."""
    return ROTULOS_STATUS[status]


@bp.get("/")
@login_required
def inicio():
    """Dashboard de laboratórios (SPEC-04 RF-022; Issue #17). Todos os perfis veem.

    Filtros por GET (?bloco=...&status=...). Quando o pedido vem do HTMX (os filtros
    mudaram), devolve só o pedaço com totais e cards; senão, a página inteira.
    """
    bloco = request.args.get("bloco", "")
    status = dashboard.ler_status(request.args.get("status"))
    contexto = {
        "painel": dashboard.montar(bloco, status),
        "blocos": dashboard.blocos(),
        "bloco_escolhido": bloco.strip(),
        "status_escolhido": status,
        "filtros_status": dashboard.FILTROS_STATUS,
        "Status": StatusEquipamento,
    }
    modelo = "_partials/painel_salas.html" if request.headers.get("HX-Request") == "true" \
        else "inicio.html"
    resposta = make_response(render_template(modelo, **contexto))
    # O mesmo endereço devolve a página inteira ou só o pedaço: o navegador não deve misturar.
    resposta.vary.add("HX-Request")
    return resposta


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
    fora de app/static, então não há outro caminho para chegar ao arquivo.
    Foto de ocorrência oculta: só o Administrador (Issue #25)."""
    if not imagens.nome_valido(nome):
        abort(404)
    ocorrencia = ocorrencias.da_foto(nome)
    if ocorrencia is not None and ocorrencia.excluido and not pode(current_user, Acao.MODERAR):
        abort(404)
    resposta = send_from_directory(current_app.config["IMAGEM_DIR"], nome)
    # Nunca em cache compartilhado. A de ocorrência pode ser ocultada a qualquer momento:
    # o navegador pergunta de novo a cada vez.
    resposta.headers["Cache-Control"] = "private, max-age=3600" if ocorrencia is None \
        else "private, no-cache"
    resposta.headers["X-Content-Type-Options"] = "nosniff"
    return resposta
