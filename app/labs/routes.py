"""Planta da sala (Issue #18) e histórico do equipamento (Issue #20) — SPEC-04, UC06:
todos os perfis veem. Mover, mudar o tamanho (Issue #21), mudar de sala e transferir
periférico (Issue #22) — SPEC-05, UC10; observações (Issue #23) — UC11: Servidor e
Administrador."""
from zoneinfo import ZoneInfo

from flask import abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user
from markupsafe import Markup

from app.auth.decoradores import exige
from app.domain import texto_rico
from app.domain.erros import ConflitoDeEstado
from app.domain.exclusao import INCLUIR_EXCLUIDOS
from app.domain.icones import CODIGOS
from app.domain.permissoes import Acao, pode
from app.extensions import db
from app.labs import bp
from app.models import Equipamento, Perfil, Periferico, Sala, TamanhoIcone
from app.services import equipamentos as servico_equipamentos
from app.services import historico as servico_historico
from app.services import layout as servico_layout
from app.services import observacoes as servico_observacoes
from app.services import ocorrencias as servico_ocorrencias
from app.services import planta as servico_planta


FUSO_LOCAL = ZoneInfo("America/Fortaleza")   # Paraíba; o banco guarda em UTC


@bp.app_template_filter("data_hora_local")
def data_hora_local(momento):
    return momento.astimezone(FUSO_LOCAL).strftime("%d/%m/%Y, %H:%M")


@bp.app_template_filter("codigo_icone")
def codigo_icone(nome):
    """Nome do ícone → letra da fonte Bootstrap Icons (dentro do SVG não dá para usar <i>)."""
    return CODIGOS[nome]


@bp.app_template_filter("observacao")
def observacao(texto):
    """Observação com a formatação permitida. Markup = "pode mostrar como HTML": só é seguro
    porque exibir() limpa o texto antes."""
    return Markup(texto_rico.exibir(texto))


bp.add_app_template_filter(texto_rico.sem_formatacao, "sem_formatacao")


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
        equipamento = buscar_equipamento(request.args.get("equipamento", type=int))
        if equipamento is not None and equipamento.sala_id != sala.id:
            equipamento = None
        detalhes = servico_planta.detalhar(equipamento)
    return pagina_planta(sala, detalhes, mostrar_detalhes=pedido is not None)


@bp.get("/equipamentos/<int:equipamento_id>/detalhes")
@exige(Acao.VISUALIZAR)
def detalhes_equipamento(equipamento_id):
    """Só o painel de detalhes, pedido pelo HTMX ao clicar num ícone da planta.

    Se o equipamento foi excluído com a planta aberta, o painel avisa (status 200,
    porque o HTMX não mostra respostas 404)."""
    detalhes = servico_planta.detalhar(buscar_equipamento(equipamento_id))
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
    # A planta aberta é de outra sala: o equipamento já foi levado de lá (Issue #22).
    if request.form.get("sala", equipamento.sala_id, type=int) != equipamento.sala_id:
        raise ConflitoDeEstado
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
        return pagina_planta(equipamento.sala, detalhes, mostrar_detalhes=True,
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
                           eventos=servico_historico.do_equipamento(
                               equipamento, com_ocultas=pode(current_user, Acao.MODERAR)))


@bp.route("/equipamentos/<int:equipamento_id>/mudar-sala", methods=["GET", "POST"])
@exige(Acao.MOVER_EQUIPAMENTOS)
def mudar_sala(equipamento_id):
    """Leva o equipamento para outra sala, no primeiro lugar livre, e abre a planta de lá.
    Só pede X e Y se não houver lugar livre para o tamanho do ícone."""
    destino_id = request.form.get("sala", type=int)
    if request.method == "GET" or destino_id is None:
        equipamento = buscar_equipamento(equipamento_id)
        if equipamento is None or equipamento.sala.excluido:
            abort(404)
        erro = servico_layout.MSG_ESCOLHA_SALA if request.method == "POST" else None
        return _tela_mudar_sala(equipamento, erro), 422 if erro else 200

    equipamento = servico_layout.travar(equipamento_id, destino_id)
    if equipamento is None:
        abort(404)
    erro, pedir_posicao = servico_layout.mudar_de_sala(
        current_user, equipamento, destino_id, request.form.get("x", ""), request.form.get("y", ""))
    if erro:
        db.session.rollback()   # solta as travas; nada foi mudado
        return _tela_mudar_sala(equipamento, erro, pedir_posicao), 409
    db.session.commit()
    flash(f"“{equipamento.nome}” agora está em {equipamento.sala.nome} ({equipamento.sala.bloco}). "
          "Se quiser outro lugar, use “Editar layout”.", "success")
    return redirect(url_for("labs.planta", sala_id=equipamento.sala_id, equipamento=equipamento.id))


@bp.route("/perifericos/<int:periferico_id>/transferir", methods=["GET", "POST"])
@exige(Acao.MOVER_EQUIPAMENTOS)
def transferir_periferico(periferico_id):
    """Passa o periférico para outro equipamento, da mesma sala ou de outra."""
    periferico = db.session.get(Periferico, periferico_id)
    if periferico is None or periferico.excluido or periferico.equipamento.excluido:
        abort(404)
    erro, status = None, 200
    if request.method == "POST":
        destino_id = request.form.get("equipamento", type=int)
        if destino_id is None:
            erro, status = servico_layout.MSG_ESCOLHA_EQUIPAMENTO, 422
        else:
            erro = servico_layout.transferir_periferico(current_user, periferico, destino_id)
            status = 409
        if not erro:
            db.session.commit()
            novo = periferico.equipamento
            flash(f"“{periferico.nome}” agora está ligado a “{novo.nome}”.", "success")
            return redirect(url_for("labs.planta", sala_id=novo.sala_id, equipamento=novo.id))
        db.session.rollback()
    return render_template("labs/transferir_periferico.html", periferico=periferico, erro=erro,
                           grupos=servico_layout.equipamentos_de_destino(periferico)), status


@bp.route("/salas/<int:sala_id>/observacoes", methods=["GET", "POST"])
@exige(Acao.EDITAR_OBSERVACOES)
def observacoes_sala(sala_id):
    sala = db.session.get(Sala, sala_id)
    if sala is None or sala.excluido:
        abort(404)
    return _editar_observacoes(sala, "Sala", url_for("labs.planta", sala_id=sala.id))


@bp.route("/equipamentos/<int:equipamento_id>/observacoes", methods=["GET", "POST"])
@exige(Acao.EDITAR_OBSERVACOES)
def observacoes_equipamento(equipamento_id):
    equipamento = buscar_equipamento(equipamento_id)
    if equipamento is None or equipamento.sala.excluido:
        abort(404)
    return _editar_observacoes(equipamento, "Equipamento", url_for(
        "labs.planta", sala_id=equipamento.sala_id, equipamento=equipamento.id))


@bp.post("/observacoes/previa")
@exige(Acao.EDITAR_OBSERVACOES)
def previa_observacoes():
    """Como o texto vai ficar, já limpo. Nada é gravado."""
    maximo = current_app.config["OBSERVACAO_MAX_CARACTERES"]
    texto = request.form.get("observacoes", "").replace("\r\n", "\n")[:maximo]
    return render_template("_partials/observacao.html", texto=texto_rico.limpar(texto))


def _editar_observacoes(item, tipo, voltar):
    texto, erro = texto_rico.para_editar(item.observacoes), None
    if request.method == "POST":
        texto = request.form.get("observacoes", "")
        erro = servico_observacoes.salvar(current_user, item, texto)
        if not erro:
            db.session.commit()   # observação + log juntos
            flash("Observações salvas.", "success")
            return redirect(voltar)
        db.session.rollback()
    return render_template("labs/observacoes.html", item=item, tipo=tipo, voltar=voltar,
                           texto=texto, erro=erro,
                           maximo=current_app.config["OBSERVACAO_MAX_CARACTERES"]), 422 if erro else 200


def _tela_mudar_sala(equipamento, erro=None, pedir_posicao=False):
    return render_template("labs/mudar_sala.html", equipamento=equipamento, erro=erro,
                           pedir_posicao=pedir_posicao,
                           salas=servico_layout.salas_de_destino(equipamento))


def pagina_planta(sala, detalhes, **extra):
    return render_template("labs/planta.html", sala=sala, detalhes=detalhes, tamanhos=TamanhoIcone,
                           equipamentos=servico_equipamentos.listar(sala),
                           recentes=servico_ocorrencias.recentes_da_sala(sala), **extra)


def buscar_equipamento(equipamento_id):
    """Equipamento ativo, ou None."""
    if equipamento_id is None:
        return None
    equipamento = db.session.get(Equipamento, equipamento_id)
    return None if equipamento is None or equipamento.excluido else equipamento
