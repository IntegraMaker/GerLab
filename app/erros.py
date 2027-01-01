"""Páginas de erro do GERLab (Issue #6).

Ficam num lugar só para que toda rota responda do mesmo jeito.

- Página normal → página inteira (erros/403.html, erros/409.html, erros/400.html, erros/413.html).
- Pedido do HTMX (cabeçalho HX-Request) → só um pedacinho (_partials/erro.html),
  colocado na área de avisos (#avisos) do layout pelos cabeçalhos
  HX-Retarget e HX-Reswap.
"""
from flask import current_app, render_template, request

from app.domain.erros import ConflitoDeEstado, ImagemGrandeDemais, ImagemInvalida, PermissaoNegada


def _veio_do_htmx():
    return request.headers.get("HX-Request") == "true"


def _responder(codigo):
    # Limite e formatos de imagem, mostrados nas mensagens de 400 e 413 (RF-012).
    contexto = {"codigo": codigo, "imagem_max_mb": current_app.config["IMAGEM_MAX_MB"]}
    if _veio_do_htmx():
        cabecalhos = {"HX-Retarget": "#avisos", "HX-Reswap": "innerHTML"}
        return render_template("_partials/erro.html", **contexto), codigo, cabecalhos
    return render_template(f"erros/{codigo}.html", **contexto), codigo


def registrar_erros(app):
    @app.errorhandler(403)
    def proibido(_erro):
        return _responder(403)

    @app.errorhandler(PermissaoNegada)
    def permissao_negada(_erro):
        return _responder(403)

    @app.errorhandler(409)
    def conflito(_erro):
        return _responder(409)

    @app.errorhandler(ConflitoDeEstado)
    def conflito_de_estado(_erro):
        return _responder(409)

    # Imagens (RF-012, Issue #15). Só o erro de IMAGEM vira a página 400 de imagem;
    # outros 400 (ex.: token CSRF faltando) continuam com a resposta padrão.
    @app.errorhandler(ImagemInvalida)
    def imagem_invalida(_erro):
        return _responder(400)

    # 413: o pedido passou de MAX_CONTENT_LENGTH (o Flask recusa antes de ler)
    # ou a imagem passou de IMAGEM_MAX_MB (o serviço recusa).
    @app.errorhandler(413)
    def grande_demais(_erro):
        return _responder(413)

    @app.errorhandler(ImagemGrandeDemais)
    def imagem_grande_demais(_erro):
        return _responder(413)
