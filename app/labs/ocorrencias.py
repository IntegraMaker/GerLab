"""Rotas das ocorrências (SPEC-06 RF-015, UC08; Issue #25).

Registrar: todos os perfis, no painel ao lado da planta (HTMX) ou, sem JavaScript, na
própria página da planta. Ocultar: só o Administrador, em página própria.
"""
from flask import abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.auth.decoradores import exige
from app.domain.erros import ConflitoDeEstado, ImagemGrandeDemais, ImagemInvalida
from app.domain.permissoes import Acao
from app.extensions import db
from app.labs import bp
from app.labs.routes import buscar_equipamento, pagina_planta
from app.limites import aceita_pedido_com_foto
from app.models import TamanhoIcone
from app.services import equipamentos as servico_equipamentos
from app.services import ocorrencias as servico
from app.services import planta as servico_planta


@bp.route("/equipamentos/<int:equipamento_id>/ocorrencias/nova", methods=["GET", "POST"])
@aceita_pedido_com_foto
@exige(Acao.REGISTRAR_OCORRENCIA)
def nova_ocorrencia(equipamento_id):
    equipamento = buscar_equipamento(equipamento_id)
    if equipamento is None or equipamento.sala.excluido:
        if request.method == "POST" or _htmx():
            raise ConflitoDeEstado   # foi excluído com a planta aberta
        abort(404)
    if request.method == "GET":
        return _formulario(equipamento)

    try:
        ocorrencia, erros = servico.registrar(
            current_user, equipamento, request.form.get("texto"),
            request.form.get("periferico"), request.files.get("foto"))
        status = 422
    except (ImagemInvalida, ImagemGrandeDemais) as erro:
        grande = isinstance(erro, ImagemGrandeDemais)
        status = 413 if grande else 400
        maximo = current_app.config["IMAGEM_MAX_MB"]
        erros = {"foto": f"{'Foto grande demais' if grande else 'Arquivo não aceito'}. "
                         f"Envie uma foto JPG ou PNG de até {maximo} MB."}
    if erros:
        db.session.rollback()
        return _formulario(equipamento, erros), status

    db.session.commit()   # ocorrência + log juntos
    if _htmx():
        return render_template(
            "_partials/ocorrencia_registrada.html", tamanhos=TamanhoIcone,
            detalhes=servico_planta.detalhar(equipamento),
            recentes=servico.recentes_da_sala(equipamento.sala))
    flash("Ocorrência registrada.", "success")
    return redirect(url_for("labs.planta", sala_id=equipamento.sala_id, equipamento=equipamento.id))


@bp.route("/ocorrencias/<int:ocorrencia_id>/ocultar", methods=["GET", "POST"])
@exige(Acao.MODERAR)
def ocultar_ocorrencia(ocorrencia_id):
    ocorrencia = servico.buscar(ocorrencia_id)
    if ocorrencia is None:
        abort(404)
    if ocorrencia.excluido:
        raise ConflitoDeEstado
    # Volta ao histórico: é onde o Administrador continua vendo a ocorrência.
    voltar = url_for("labs.historico", equipamento_id=ocorrencia.equipamento_id)
    erro = None
    if request.method == "POST":
        erro = servico.ocultar(current_user, ocorrencia, request.form.get("justificativa"))
        if not erro:
            db.session.commit()
            flash("Ocorrência ocultada. Só Administradores ainda a veem, neste histórico.", "success")
            return redirect(voltar)
        db.session.rollback()
    return render_template("labs/ocultar_ocorrencia.html", ocorrencia=ocorrencia, erro=erro,
                           voltar=voltar, maximo=servico.JUSTIFICATIVA_MAX,
                           digitado=request.form.get("justificativa", "")), 422 if erro else 200


def _htmx():
    return request.headers.get("HX-Request") == "true"


def _formulario(equipamento, erros=None):
    nova = {"equipamento": equipamento, "erros": erros or {}, "digitado": request.form,
            "perifericos": servico_equipamentos.perifericos_de(equipamento),
            "texto_max": current_app.config["OCORRENCIA_MAX_CARACTERES"],
            "imagem_max_mb": current_app.config["IMAGEM_MAX_MB"]}
    if _htmx():
        return render_template("_partials/ocorrencia_form.html", nova=nova)
    return pagina_planta(equipamento.sala, None, nova=nova)
