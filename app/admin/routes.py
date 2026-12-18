"""Rotas do Administrador: categorias (SPEC-03 RF-028, RF-011, UC23; Issue #13),
salas (SPEC-03 RF-006, RF-011, UC13; Issue #14) e equipamentos e periféricos
(SPEC-03 RF-007, RF-012, UC14; Issue #16)."""
from flask import abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user
from wtforms.fields.choices import SelectChoice

from app.admin import bp
from app.admin.forms import (FormularioCategoria, FormularioConfirmacao, FormularioEquipamento,
                             FormularioPeriferico, FormularioSala)
from app.auth.decoradores import exige
from app.domain.erros import ImagemGrandeDemais, ImagemInvalida
from app.domain.icones import ICONES
from app.domain.permissoes import Acao
from app.extensions import db
from app.limites import aceita_pedido_com_foto
from app.models import Categoria, Equipamento, Periferico, Sala
from app.services import categorias as servico
from app.services import equipamentos as servico_equipamentos
from app.services import imagens
from app.services import perifericos as servico_perifericos
from app.services import salas as servico_salas


def _categoria_ou_404(categoria_id):
    # Categoria excluída não aparece na consulta padrão (exclusão lógica) → 404.
    categoria = db.session.get(Categoria, categoria_id)
    if categoria is None or categoria.excluido:
        abort(404)
    return categoria


def _formulario_com_erros(formulario, erros):
    for campo, mensagens in erros.items():
        formulario[campo].errors = mensagens


@bp.get("/categorias")
@exige(Acao.GERENCIAR_CADASTROS)
def categorias():
    return render_template("admin/categorias.html", categorias=servico.listar(), icones=ICONES)


@bp.route("/categorias/nova", methods=["GET", "POST"])
@exige(Acao.GERENCIAR_CADASTROS)
def nova_categoria():
    formulario = FormularioCategoria()
    if formulario.validate_on_submit():
        categoria, erros = servico.criar(current_user, formulario.nome.data,
                                         formulario.tipo.data, formulario.icone.data)
        if not erros:
            db.session.commit()   # categoria + log de auditoria juntos
            flash(f"Categoria “{categoria.nome}” criada.", "success")
            return redirect(url_for("admin.categorias"))
        db.session.rollback()
        _formulario_com_erros(formulario, erros)
    status = 400 if formulario.is_submitted() else 200
    return render_template("admin/categoria_form.html", formulario=formulario,
                           categoria=None, icones=ICONES), status


@bp.route("/categorias/<int:categoria_id>/editar", methods=["GET", "POST"])
@exige(Acao.GERENCIAR_CADASTROS)
def editar_categoria(categoria_id):
    categoria = _categoria_ou_404(categoria_id)
    formulario = FormularioCategoria(obj=categoria)
    if formulario.validate_on_submit():
        erros = servico.editar(current_user, categoria, formulario.nome.data, formulario.icone.data)
        if not erros:
            db.session.commit()
            flash(f"Categoria “{categoria.nome}” salva.", "success")
            return redirect(url_for("admin.categorias"))
        db.session.rollback()
        _formulario_com_erros(formulario, erros)
    status = 400 if formulario.is_submitted() else 200
    return render_template("admin/categoria_form.html", formulario=formulario,
                           categoria=categoria, icones=ICONES), status


@bp.route("/categorias/<int:categoria_id>/excluir", methods=["GET", "POST"])
@exige(Acao.GERENCIAR_CADASTROS)
def excluir_categoria(categoria_id):
    """GET mostra a confirmação (RF-011); só o POST (botão "Excluir") exclui."""
    categoria = _categoria_ou_404(categoria_id)
    formulario = FormularioCategoria()   # só pelo token CSRF
    if formulario.is_submitted():
        if not formulario.validate_on_submit():
            abort(400)
        nome = categoria.nome
        em_uso = servico.excluir(current_user, categoria)
        if not em_uso:
            db.session.commit()
            flash(f"Categoria “{nome}” excluída.", "success")
            return redirect(url_for("admin.categorias"))
        db.session.rollback()   # em uso (ALT-004): nada muda
        return render_template("admin/categoria_excluir.html", categoria=categoria,
                               formulario=formulario, em_uso=em_uso), 409
    return render_template("admin/categoria_excluir.html", categoria=categoria,
                           formulario=formulario, em_uso=servico.em_uso(categoria))


# --- Salas (Issue #14) ---------------------------------------------------------------

def _sala_ou_404(sala_id):
    sala = db.session.get(Sala, sala_id)
    if sala is None or sala.excluido:
        abort(404)
    return sala


def _metros(valor):
    """12.50 → "12,50" (como o brasileiro escreve) para preencher o formulário de edição."""
    return f"{valor:.2f}".replace(".", ",")


def _dados_sala(formulario):
    return (formulario.nome.data, formulario.bloco.data, formulario.largura.data,
            formulario.comprimento.data, formulario.observacoes.data)


@bp.get("/salas")
@exige(Acao.GERENCIAR_CADASTROS)
def salas():
    return render_template("admin/salas.html", salas=servico_salas.listar(), metros=_metros)


@bp.route("/salas/nova", methods=["GET", "POST"])
@exige(Acao.GERENCIAR_CADASTROS)
def nova_sala():
    formulario = FormularioSala()
    if formulario.validate_on_submit():
        sala, erros = servico_salas.criar(current_user, *_dados_sala(formulario))
        if not erros:
            db.session.commit()   # sala + log de auditoria juntos
            flash(f"Sala “{sala.nome}” ({sala.bloco}) criada.", "success")
            return redirect(url_for("admin.salas"))
        db.session.rollback()
        _formulario_com_erros(formulario, erros)
    status = 400 if formulario.is_submitted() else 200
    return render_template("admin/sala_form.html", formulario=formulario, sala=None), status


@bp.route("/salas/<int:sala_id>/editar", methods=["GET", "POST"])
@exige(Acao.GERENCIAR_CADASTROS)
def editar_sala(sala_id):
    sala = _sala_ou_404(sala_id)
    formulario = FormularioSala()
    if not formulario.is_submitted():
        formulario.process(data={"nome": sala.nome, "bloco": sala.bloco,
                                 "largura": _metros(sala.largura_m),
                                 "comprimento": _metros(sala.comprimento_m),
                                 "observacoes": sala.observacoes})
    avisos, fora = [], []
    if formulario.validate_on_submit():
        erros = servico_salas.editar(current_user, sala, *_dados_sala(formulario))
        if not erros:
            db.session.commit()
            flash(f"Sala “{sala.nome}” ({sala.bloco}) salva.", "success")
            return redirect(url_for("admin.salas"))
        db.session.rollback()
        avisos, fora = erros.pop("geral", []), erros.pop("fora", [])
        _formulario_com_erros(formulario, erros)
    status = 400 if formulario.is_submitted() else 200
    return render_template("admin/sala_form.html", formulario=formulario, sala=sala,
                           avisos=avisos, fora=fora, metros=_metros), status


@bp.route("/salas/<int:sala_id>/excluir", methods=["GET", "POST"])
@exige(Acao.GERENCIAR_CADASTROS)
def excluir_sala(sala_id):
    """GET mostra a confirmação (RF-011); só o POST (botão "Excluir") exclui."""
    sala = _sala_ou_404(sala_id)
    formulario = FormularioSala()   # só pelo token CSRF
    if formulario.is_submitted():
        if not formulario.validate_on_submit():
            abort(400)
        nome, bloco = sala.nome, sala.bloco
        servico_salas.excluir(current_user, sala)
        db.session.commit()   # sala, equipamentos, periféricos e logs juntos
        flash(f"Sala “{nome}” ({bloco}) excluída.", "success")
        return redirect(url_for("admin.salas"))
    return render_template("admin/sala_excluir.html", sala=sala, formulario=formulario,
                           afetados=servico_salas.afetados(sala),
                           metros=_metros)


@bp.get("/salas/<int:sala_id>")
@exige(Acao.GERENCIAR_CADASTROS)
def sala(sala_id):
    """Página da sala: dados, equipamentos e seus periféricos (até a planta, Issue #18)."""
    sala = _sala_ou_404(sala_id)
    return render_template("admin/sala.html", sala=sala, metros=_metros,
                           equipamentos=servico_equipamentos.listar(sala),
                           perifericos=servico_perifericos.por_equipamento(sala),
                           limite=servico_equipamentos.limite_por_sala())


# --- Equipamentos (Issue #16) ------------------------------------------------------

def _equipamento_ou_404(equipamento_id):
    equipamento = db.session.get(Equipamento, equipamento_id)
    if equipamento is None or equipamento.excluido or equipamento.sala.excluido:
        abort(404)
    return equipamento


def _formulario_equipamento():
    formulario = FormularioEquipamento()
    formulario.categoria.choices = [SelectChoice("", "Escolha…")] + [
        SelectChoice(str(c.id), c.nome) for c in servico_equipamentos.categorias_de_equipamento()]
    return formulario


def _dados_equipamento(formulario):
    return (formulario.nome.data, formulario.categoria.data, formulario.descricao.data,
            formulario.observacoes.data, formulario.localizacao.data)


def _erro_de_foto(erro):
    """Foto recusada vira erro no campo, com o texto do formulário mantido (RF-012)."""
    maximo = current_app.config["IMAGEM_MAX_MB"]
    if isinstance(erro, ImagemGrandeDemais):
        return {"foto": [f"Foto grande demais. Envie uma foto JPG ou PNG de até {maximo} MB."]}, 413
    return {"foto": [f"Arquivo não aceito. Envie uma foto JPG ou PNG de até {maximo} MB."]}, 400


def _tela_equipamento(formulario, sala, equipamento, status, avisos=()):
    """`avisos`: erros que não são de um campo (ex.: sala no limite de 200)."""
    return render_template("admin/equipamento_form.html", formulario=formulario, sala=sala,
                           equipamento=equipamento, avisos=avisos,
                           imagem_max_mb=current_app.config["IMAGEM_MAX_MB"]), status


@bp.route("/salas/<int:sala_id>/equipamentos/novo", methods=["GET", "POST"])
@aceita_pedido_com_foto
@exige(Acao.GERENCIAR_CADASTROS)
def novo_equipamento(sala_id):
    sala = _sala_ou_404(sala_id)
    formulario = _formulario_equipamento()
    status, avisos = 200, []
    if formulario.validate_on_submit():
        try:
            equipamento, erros = servico_equipamentos.criar(
                current_user, sala, *_dados_equipamento(formulario),
                foto=request.files.get("foto"))
            status = 400
        except (ImagemInvalida, ImagemGrandeDemais) as erro:
            erros, status = _erro_de_foto(erro)
        if not erros:
            db.session.commit()   # equipamento + log de auditoria juntos
            flash(f"Equipamento “{equipamento.nome}” cadastrado.", "success")
            return redirect(url_for("admin.sala", sala_id=sala.id))
        db.session.rollback()
        avisos = erros.pop("geral", [])
        _formulario_com_erros(formulario, erros)
    elif formulario.is_submitted():
        status = 400
    return _tela_equipamento(formulario, sala, None, status, avisos)


@bp.route("/equipamentos/<int:equipamento_id>/editar", methods=["GET", "POST"])
@aceita_pedido_com_foto
@exige(Acao.GERENCIAR_CADASTROS)
def editar_equipamento(equipamento_id):
    equipamento = _equipamento_ou_404(equipamento_id)
    formulario = _formulario_equipamento()
    if not formulario.is_submitted():
        formulario.process(data={
            "nome": equipamento.nome, "categoria": str(equipamento.categoria_id),
            "descricao": equipamento.descricao, "observacoes": equipamento.observacoes,
            "localizacao": equipamento.localizacao})
    status, avisos = 200, []
    if formulario.validate_on_submit():
        foto_antiga = None
        try:
            erros, foto_antiga = servico_equipamentos.editar(
                current_user, equipamento, *_dados_equipamento(formulario),
                foto=request.files.get("foto"), remover_foto=formulario.remover_foto.data)
            status = 400
        except (ImagemInvalida, ImagemGrandeDemais) as erro:
            erros, status = _erro_de_foto(erro)
        if not erros:
            db.session.commit()
            imagens.apagar(foto_antiga)   # só depois do commit: a foto antiga não é mais usada
            flash(f"Equipamento “{equipamento.nome}” salvo.", "success")
            return redirect(url_for("admin.sala", sala_id=equipamento.sala_id))
        db.session.rollback()
        avisos = erros.pop("geral", [])
        _formulario_com_erros(formulario, erros)
    elif formulario.is_submitted():
        status = 400
    return _tela_equipamento(formulario, equipamento.sala, equipamento, status, avisos)


# --- Periféricos (Issue #16, Etapa 2) ----------------------------------------------

def _periferico_ou_404(periferico_id):
    periferico = db.session.get(Periferico, periferico_id)
    if periferico is None or periferico.excluido:
        abort(404)
    _equipamento_ou_404(periferico.equipamento_id)   # equipamento ou sala excluídos → 404
    return periferico


def _formulario_periferico():
    formulario = FormularioPeriferico()
    formulario.categoria.choices = [SelectChoice("", "Escolha…")] + [
        SelectChoice(str(c.id), c.nome) for c in servico_perifericos.categorias_de_periferico()]
    return formulario


def _tela_periferico(formulario, equipamento, periferico, status):
    return render_template("admin/periferico_form.html", formulario=formulario,
                           equipamento=equipamento, periferico=periferico), status


@bp.route("/equipamentos/<int:equipamento_id>/perifericos/novo", methods=["GET", "POST"])
@exige(Acao.GERENCIAR_CADASTROS)
def novo_periferico(equipamento_id):
    equipamento = _equipamento_ou_404(equipamento_id)
    formulario = _formulario_periferico()
    status = 200
    if formulario.validate_on_submit():
        periferico, erros = servico_perifericos.criar(
            current_user, equipamento, formulario.nome.data, formulario.categoria.data)
        if not erros:
            db.session.commit()   # periférico + log de auditoria juntos
            flash(f"Periférico “{periferico.nome}” adicionado a {equipamento.nome}.", "success")
            return redirect(url_for("admin.sala", sala_id=equipamento.sala_id))
        db.session.rollback()
        for aviso in erros.pop("geral", []):
            flash(aviso, "danger")
        _formulario_com_erros(formulario, erros)
        status = 400
    elif formulario.is_submitted():
        status = 400
    return _tela_periferico(formulario, equipamento, None, status)


@bp.route("/perifericos/<int:periferico_id>/editar", methods=["GET", "POST"])
@exige(Acao.GERENCIAR_CADASTROS)
def editar_periferico(periferico_id):
    periferico = _periferico_ou_404(periferico_id)
    formulario = _formulario_periferico()
    if not formulario.is_submitted():
        formulario.process(data={"nome": periferico.nome,
                                 "categoria": str(periferico.categoria_id)})
    status = 200
    if formulario.validate_on_submit():
        erros = servico_perifericos.editar(current_user, periferico, formulario.nome.data,
                                           formulario.categoria.data)
        if not erros:
            db.session.commit()
            flash(f"Periférico “{periferico.nome}” salvo.", "success")
            return redirect(url_for("admin.sala", sala_id=periferico.equipamento.sala_id))
        db.session.rollback()
        _formulario_com_erros(formulario, erros)
        status = 400
    elif formulario.is_submitted():
        status = 400
    return _tela_periferico(formulario, periferico.equipamento, periferico, status)


# --- Exclusões de equipamento e periférico (Issue #16, Etapa 3) ----------------------

@bp.route("/equipamentos/<int:equipamento_id>/excluir", methods=["GET", "POST"])
@exige(Acao.GERENCIAR_CADASTROS)
def excluir_equipamento(equipamento_id):
    """GET mostra a confirmação com os periféricos que saem junto (RF-011); só o POST exclui."""
    equipamento = _equipamento_ou_404(equipamento_id)
    formulario = FormularioConfirmacao()
    if formulario.is_submitted():
        if not formulario.validate_on_submit():
            abort(400)
        nome, sala_id = equipamento.nome, equipamento.sala_id
        servico_equipamentos.excluir(current_user, equipamento)
        db.session.commit()   # equipamento, periféricos e logs juntos
        flash(f"Equipamento “{nome}” excluído.", "success")
        return redirect(url_for("admin.sala", sala_id=sala_id))
    return render_template("admin/equipamento_excluir.html", equipamento=equipamento,
                           formulario=formulario,
                           perifericos=servico_equipamentos.perifericos_de(equipamento))


@bp.route("/perifericos/<int:periferico_id>/excluir", methods=["GET", "POST"])
@exige(Acao.GERENCIAR_CADASTROS)
def excluir_periferico(periferico_id):
    """GET mostra a confirmação (RF-011); só o POST exclui."""
    periferico = _periferico_ou_404(periferico_id)
    formulario = FormularioConfirmacao()
    if formulario.is_submitted():
        if not formulario.validate_on_submit():
            abort(400)
        nome, sala_id = periferico.nome, periferico.equipamento.sala_id
        servico_perifericos.excluir(current_user, periferico)
        db.session.commit()
        flash(f"Periférico “{nome}” excluído.", "success")
        return redirect(url_for("admin.sala", sala_id=sala_id))
    return render_template("admin/periferico_excluir.html", periferico=periferico,
                           formulario=formulario)
