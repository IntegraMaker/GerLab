"""Rotas do Administrador: categorias (SPEC-03 RF-028, RF-011, UC23; Issue #13)
e salas (SPEC-03 RF-006, RF-011, UC13; Issue #14)."""
from flask import abort, flash, redirect, render_template, url_for
from flask_login import current_user

from app.admin import bp
from app.admin.forms import FormularioCategoria, FormularioSala
from app.auth.decoradores import exige
from app.domain.icones import ICONES
from app.domain.permissoes import Acao
from app.extensions import db
from app.models import Categoria, Sala
from app.services import categorias as servico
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
        servico.excluir(current_user, categoria)
        db.session.commit()
        flash(f"Categoria “{nome}” excluída.", "success")
        return redirect(url_for("admin.categorias"))
    return render_template("admin/categoria_excluir.html", categoria=categoria,
                           formulario=formulario)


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
    if formulario.validate_on_submit():
        erros = servico_salas.editar(current_user, sala, *_dados_sala(formulario))
        if not erros:
            db.session.commit()
            flash(f"Sala “{sala.nome}” ({sala.bloco}) salva.", "success")
            return redirect(url_for("admin.salas"))
        db.session.rollback()
        _formulario_com_erros(formulario, erros)
    status = 400 if formulario.is_submitted() else 200
    return render_template("admin/sala_form.html", formulario=formulario, sala=sala), status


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
        db.session.commit()
        flash(f"Sala “{nome}” ({bloco}) excluída.", "success")
        return redirect(url_for("admin.salas"))
    return render_template("admin/sala_excluir.html", sala=sala, formulario=formulario,
                           metros=_metros)
