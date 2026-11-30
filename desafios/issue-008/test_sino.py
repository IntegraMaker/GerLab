"""Testes do microdesafio da Issue #8. NÃO ALTERE este arquivo."""
import pytest

from sino import contar_nao_lidas, marcar_todas


@pytest.fixture
def avisos():
    return [
        {"para": "Ana", "texto": "Falha no PC 3", "lido": False},
        {"para": "Bruno", "texto": "Chamado aberto", "lido": False},
        {"para": "Ana", "texto": "Chamado resolvido", "lido": True},
        {"para": "Ana", "texto": "Falha no PC 7", "lido": False},
    ]


def test_conta_so_as_nao_lidas_da_pessoa(avisos):
    assert contar_nao_lidas(avisos, "Ana") == 2
    assert contar_nao_lidas(avisos, "Bruno") == 1


def test_pessoa_sem_avisos_tem_zero(avisos):
    assert contar_nao_lidas(avisos, "Carla") == 0


def test_marcar_todas_marca_os_avisos_da_pessoa(avisos):
    marcar_todas(avisos, "Ana")
    assert [a["lido"] for a in avisos if a["para"] == "Ana"] == [True, True, True]


def test_marcar_todas_nao_mexe_nos_avisos_dos_outros(avisos):
    marcar_todas(avisos, "Ana")
    assert avisos[1] == {"para": "Bruno", "texto": "Chamado aberto", "lido": False}


def test_marcar_todas_zera_so_o_sino_da_pessoa(avisos):
    marcar_todas(avisos, "Ana")
    assert contar_nao_lidas(avisos, "Ana") == 0
    assert contar_nao_lidas(avisos, "Bruno") == 1
