"""Testes do microdesafio da Issue #10. NÃO ALTERE este arquivo."""
import pytest

from pulseira import pode_pedir_outra, situacao


def test_quem_nunca_pediu_pode_pedir():
    assert pode_pedir_outra(None) is True


@pytest.mark.parametrize("segundos", [0, 40, 59])
def test_antes_de_um_minuto_nao_pode(segundos):
    assert pode_pedir_outra(segundos) is False


@pytest.mark.parametrize("segundos", [60, 120])
def test_a_partir_de_um_minuto_pode(segundos):
    assert pode_pedir_outra(segundos) is True


@pytest.mark.parametrize("horas", [0, 23])
def test_nova_e_dentro_do_prazo_e_valida(horas):
    assert situacao(False, horas) == "VALIDA"


@pytest.mark.parametrize("horas", [24, 25])
def test_com_24_horas_ou_mais_esta_vencida(horas):
    assert situacao(False, horas) == "VENCIDA"


@pytest.mark.parametrize("horas", [1, 25])
def test_usada_e_sempre_invalida(horas):
    assert situacao(True, horas) == "INVALIDA"
