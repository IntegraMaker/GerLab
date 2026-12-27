"""Clique duplo não envia o formulário duas vezes (correção da Issue #16).

O comportamento é do navegador (app/static/js/envio-unico.js); aqui só garantimos
que as páginas carregam a proteção.
"""
from app.models import Perfil
from tests.test_layout import Tela


def test_paginas_carregam_a_protecao_contra_clique_duplo(app, banco):
    tela = Tela(app, banco, Perfil.ADMINISTRADOR)
    assert "js/envio-unico.js" in tela.html("/admin/salas/nova")
    with app.app_context():
        assert "js/envio-unico.js" in app.test_client().get("/entrar").get_data(as_text=True)
