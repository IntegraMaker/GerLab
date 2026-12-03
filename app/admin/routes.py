"""Rotas do Administrador: categorias (SPEC-03 RF-028, RF-011, UC23; Issue #13)."""
from flask import abort, flash, redirect, render_template, url_for
from flask_login import current_user

from app.admin import bp
from app.admin.forms import FormularioCategoria
from app.auth.decoradores import exige
from app.domain.icones import ICONES
from app.domain.permissoes import Acao
from app.extensions import db
from app.models import Categoria
from app.services import categorias as servico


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
