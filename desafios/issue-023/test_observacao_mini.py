"""Testes do microdesafio da Issue #23. NÃO ALTERE este arquivo."""
import pytest

from observacao import so_permitidas, trocar


@pytest.mark.parametrize("marcas, esperado", [
    (["b", "script", "i"], ["b", "i"]),
    (["a", "li", "ul"], ["a", "li", "ul"]),
    (["xyz", "img", "video"], []),
    ([], []),
])
def test_so_passa_o_que_e_permitido(marcas, esperado):
    assert so_permitidas(marcas) == esperado


def test_a_lista_recebida_nao_muda():
    marcas = ["b", "script"]
    so_permitidas(marcas)
    assert marcas == ["b", "script"]


@pytest.mark.parametrize("antigo, novo", [("Sala sem internet", "Internet voltou"), ("", "Primeira")])
def test_trocar_devolve_o_anterior(antigo, novo):
    assert trocar({"observacoes": antigo}, novo) == antigo


def test_trocar_grava_o_novo():
    item = {"observacoes": "Sala sem internet"}
    trocar(item, "Internet voltou")
    assert item["observacoes"] == "Internet voltou"
