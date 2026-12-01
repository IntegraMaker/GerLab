"""Testes do microdesafio da Issue #9. NÃO ALTERE este arquivo."""
import pytest

from cracha import perfil_do_dominio, prefixo_valido


def test_prefixo_normal_e_valido():
    assert prefixo_valido("joao.lima") is True


@pytest.mark.parametrize("prefixo", ["", "joao@", "joao@ifpb.edu.br"])
def test_prefixo_vazio_ou_com_arroba_nao_vale(prefixo):
    assert prefixo_valido(prefixo) is False


def test_dominio_academico_vira_estudante():
    assert perfil_do_dominio("academico.ifpb.edu.br") == "ESTUDANTE"


def test_dominio_ifpb_vira_servidor():
    assert perfil_do_dominio("ifpb.edu.br") == "SERVIDOR"


def test_outro_dominio_nao_tem_perfil():
    assert perfil_do_dominio("gmail.com") is None
