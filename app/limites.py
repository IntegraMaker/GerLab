"""Limite de tamanho do pedido por rota (RF-012; decisão da Issue #16).

O limite geral (MAX_CONTENT_LENGTH, ~5 MB) barra o pedido ANTES de ler o formulário,
e aí o texto digitado se perde. Telas com foto ganham uma folga maior: a foto
acima de 5 MB chega até a rota, que a recusa com 413 e devolve o formulário com o
texto mantido.

Uso, em cima de uma rota (logo abaixo do @bp.route):

    @bp.route("/salas/<int:sala_id>/equipamentos/novo", methods=["GET", "POST"])
    @aceita_pedido_com_foto
    @exige(Acao.GERENCIAR_CADASTROS)
    def novo_equipamento(sala_id): ...

O ajuste precisa acontecer antes de qualquer leitura do formulário — inclusive a do
token CSRF. Por isso registrar_limites(app) é chamado antes de csrf.init_app(app).
"""
from flask import current_app, request


def aceita_pedido_com_foto(rota):
    rota.aceita_pedido_com_foto = True
    return rota


def registrar_limites(app):
    @app.before_request
    def _ajustar_limite():
        rota = current_app.view_functions.get(request.endpoint)
        if getattr(rota, "aceita_pedido_com_foto", False):
            request.max_content_length = current_app.config["FORM_COM_FOTO_MAX_MB"] * 1024 * 1024
