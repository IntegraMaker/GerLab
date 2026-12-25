"""Planta da sala (Issue #18) e histórico do equipamento (Issue #20) — SPEC-04, UC06.
Todos os perfis veem."""
from zoneinfo import ZoneInfo

from flask import abort, render_template, request
from flask_login import current_user

from app.auth.decoradores import exige
from app.domain.exclusao import INCLUIR_EXCLUIDOS
from app.domain.icones import CODIGOS
from app.domain.permissoes import Acao
from app.extensions import db
from app.labs import bp
from app.models import Equipamento, Perfil, Sala
from app.services import equipamentos as servico_equipamentos
from app.services import historico as servico_historico
from app.services import planta as servico_planta


FUSO_LOCAL = ZoneInfo("America/Fortaleza")   # Paraíba; o banco guarda em UTC


@bp.app_template_filter("data_hora_local")
def data_hora_local(momento):
    return momento.astimezone(FUSO_LOCAL).strftime("%d/%m/%Y, %H:%M")


@bp.app_template_filter("codigo_icone")
def codigo_icone(nome):
    """Nome do ícone → letra da fonte Bootstrap Icons (dentro do SVG não dá para usar <i>)."""
    return CODIGOS[nome]


@bp.get("/salas/<int:sala_id>/planta")
@exige(Acao.VISUALIZAR)
def planta(sala_id):
    """Página da planta. Com ?equipamento=<id>, já abre com os detalhes dele:
    é para onde o ícone leva quando o navegador está sem JavaScript."""
    sala = db.session.get(Sala, sala_id)
    if sala is None or sala.excluido:
        abort(404)
    pedido = request.args.get("equipamento")
    detalhes = None
    if pedido is not None:
        equipamento = _equipamento(request.args.get("equipamento", type=int))
        if equipamento is not None and equipamento.sala_id != sala.id:
            equipamento = None
        detalhes = servico_planta.detalhar(equipamento)
    return render_template("labs/planta.html", sala=sala, detalhes=detalhes,
                           mostrar_detalhes=pedido is not None,
                           equipamentos=servico_equipamentos.listar(sala))


@bp.get("/equipamentos/<int:equipamento_id>/detalhes")
@exige(Acao.VISUALIZAR)
def detalhes_equipamento(equipamento_id):
    """Só o painel de detalhes, pedido pelo HTMX ao clicar num ícone da planta.

    Se o equipamento foi excluído com a planta aberta, o painel avisa (status 200,
    porque o HTMX não mostra respostas 404)."""
    detalhes = servico_planta.detalhar(_equipamento(equipamento_id))
    return render_template("_partials/equipamento_detalhes.html", detalhes=detalhes)


@bp.get("/equipamentos/<int:equipamento_id>/historico")
@exige(Acao.CONSULTAR_HISTORICO)
def historico(equipamento_id):
    """Tudo o que aconteceu com o equipamento. Excluído: só o Administrador ainda vê."""
    equipamento = db.session.execute(
        db.select(Equipamento).where(Equipamento.id == equipamento_id),
        execution_options={INCLUIR_EXCLUIDOS: True}).scalar_one_or_none()
    if equipamento is None or (equipamento.excluido
                               and current_user.perfil is not Perfil.ADMINISTRADOR):
        abort(404)
    return render_template("labs/historico.html", equipamento=equipamento,
                           eventos=servico_historico.do_equipamento(equipamento))


def _equipamento(equipamento_id):
    """Equipamento ativo, ou None."""
    if equipamento_id is None:
        return None
    equipamento = db.session.get(Equipamento, equipamento_id)
    return None if equipamento is None or equipamento.excluido else equipamento
