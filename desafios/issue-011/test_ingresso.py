"""Testes do microdesafio da Issue #11. NÃO ALTERE este arquivo."""
import pytest

from ingresso import pulseira_vale, versao_depois


@pytest.mark.parametrize("versao", [1, 2, 7])
def test_pulseira_com_mesmo_numero_vale(versao):
    assert pulseira_vale(versao, versao) is True


@pytest.mark.parametrize("pulseira, banco", [(1, 2), (2, 3), (3, 2)])
def test_pulseira_com_numero_diferente_nao_vale(pulseira, banco):
    assert pulseira_vale(pulseira, banco) is False


@pytest.mark.parametrize("banco", [1, 2, 5])
def test_link_novo_sobe_a_versao(banco):
    assert versao_depois(False, banco) == banco + 1


@pytest.mark.parametrize("banco", [1, 2, 5])
def test_link_usado_nao_muda_nada(banco):
    assert versao_depois(True, banco) == banco


def test_celular_antigo_cai_depois_da_troca():
    banco = versao_depois(False, 1)
    assert pulseira_vale(1, banco) is False


def test_link_reaproveitado_nao_derruba_ninguem():
    banco = versao_depois(True, 2)
    assert pulseira_vale(2, banco) is True
