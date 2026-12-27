"""Planta da sala (Issue #18) e histórico do equipamento (Issue #20) — SPEC-04, UC06:
todos os perfis veem. Mover e mudar o tamanho (Issue #21) — SPEC-05, UC10: Servidor e
Administrador."""
from zoneinfo import ZoneInfo

from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.auth.decoradores import exige
from app.domain.exclusao import INCLUIR_EXCLUIDOS
from app.domain.icones import CODIGOS
from app.domain.permissoes import Acao
from app.extensions import db
from app.labs import bp
from app.models import Equipamento, Perfil, Sala, TamanhoIcone
from app.services import equipamentos as servico_equipamentos
from app.services import historico as servico_historico
from app.services import layout as servico_layout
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
    return _pagina_planta(sala, detalhes, mostrar_detalhes=pedido is not None)


@bp.get("/equipamentos/<int:equipamento_id>/detalhes")
@exige(Acao.VISUALIZAR)
def detalhes_equipamento(equipamento_id):
    """Só o painel de detalhes, pedido pelo HTMX ao clicar num ícone da planta.

    Se o equipamento foi excluído com a planta aberta, o painel avisa (status 200,
    porque o HTMX não mostra respostas 404)."""
    detalhes = servico_planta.detalhar(_equipamento(equipamento_id))
    return render_template("_partials/equipamento_detalhes.html", detalhes=detalhes,
                           tamanhos=TamanhoIcone)


@bp.post("/equipamentos/<int:equipamento_id>/posicao")
@exige(Acao.MOVER_EQUIPAMENTOS)
def posicionar(equipamento_id):
    """Grava posição (x, y em metros) e/ou tamanho do ícone. Quem decide se pode é o servidor.

    Pedido do HTMX (arrastar, teclado ou formulário): devolve o painel com o que ficou
    gravado. Sem JavaScript: volta à página da planta. Recusa: 409; número inválido: 422."""
    equipamento = servico_layout.travar(equipamento_id)
    if equipamento is None:
        abort(404)
    x, y, tamanho, erro = servico_layout.ler_pedido(
        equipamento, *(request.form.get(campo) for campo in ("x", "y", "tamanho")))
    status = 422 if erro else 409
    erro = erro or servico_layout.posicionar(current_user, equipamento, x, y, tamanho)
    if erro:
        db.session.rollback()   # solta as travas; nada foi mudado
    else:
        status = 200
        db.session.commit()     # mudança + log juntos

    mensagem = erro or f"“{equipamento.nome}” salvo na planta."
    detalhes = servico_planta.detalhar(equipamento)
    # Quem digitou no formulário não perde o texto; no arrastar, o painel mostra o gravado.
    digitado = request.form if erro and "formulario" in request.form else None
    if request.headers.get("HX-Request") == "true":
        return render_template("_partials/equipamento_posicionado.html", detalhes=detalhes,
                               tamanhos=TamanhoIcone, digitado=digitado, mensagem=mensagem,
                               recusado=bool(erro)), status
    if erro:
        return _pagina_planta(equipamento.sala, detalhes, mostrar_detalhes=True,
                              digitado=digitado, mensagem=mensagem, recusado=True), status
    flash(mensagem, "success")
    return redirect(url_for("labs.planta", sala_id=equipamento.sala_id, equipamento=equipamento.id))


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


def _pagina_planta(sala, detalhes, **extra):
    return render_template("labs/planta.html", sala=sala, detalhes=detalhes, tamanhos=TamanhoIcone,
                           equipamentos=servico_equipamentos.listar(sala), **extra)


def _equipamento(equipamento_id):
    """Equipamento ativo, ou None."""
    if equipamento_id is None:
        return None
    equipamento = db.session.get(Equipamento, equipamento_id)
    return None if equipamento is None or equipamento.excluido else equipamento
