"""Testes do microdesafio da Issue #13. NÃO ALTERE este arquivo."""
import pytest

from recepcao import mesmo_nome, nome_livre


@pytest.mark.parametrize("a, b", [
    ("Monitor", "Monitor"), ("Monitor", "monitor"), ("Monitor", "  MONITOR "),
])
def test_nomes_iguais_sem_diferenciar_maiusculas_e_espacos(a, b):
    assert mesmo_nome(a, b) is True


@pytest.mark.parametrize("a, b", [("Monitor", "Mouse"), ("Monitor", "Monitores")])
def test_nomes_diferentes(a, b):
    assert mesmo_nome(a, b) is False


def ativa(nome):
    return {"nome": nome, "excluida": False}


def riscada(nome):
    return {"nome": nome, "excluida": True}


def test_lista_vazia_tem_nome_livre():
    assert nome_livre("Webcam", []) is True


def test_so_nomes_diferentes_tem_nome_livre():
    assert nome_livre("Webcam", [ativa("Computador"), ativa("Mouse")]) is True


@pytest.mark.parametrize("nome", ["Mouse", "mouse", " MOUSE "])
def test_ativa_com_mesmo_nome_ocupa_o_nome(nome):
    assert nome_livre(nome, [ativa("Computador"), ativa("Mouse")]) is False


def test_riscada_com_mesmo_nome_nao_ocupa():
    assert nome_livre("computador", [riscada("Computador")]) is True


def test_uma_riscada_e_outra_ativa_com_mesmo_nome_ocupa():
    assert nome_livre("Computador", [riscada("Computador"), ativa("Computador")]) is False
