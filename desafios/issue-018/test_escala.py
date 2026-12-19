"""Testes do microdesafio da Issue #18. NÃO ALTERE este arquivo."""
import pytest

from escala import para_pixels, rotulo


@pytest.mark.parametrize("tela, esperado", [(300, 75), (800, 200)])
def test_impressora_em_3_metros(tela, esperado):
    assert para_pixels(3, 12, tela) == pytest.approx(esperado)


@pytest.mark.parametrize("tela, esperado", [(300, 150), (800, 400)])
def test_centro_da_sala_fica_no_centro_da_tela(tela, esperado):
    assert para_pixels(6, 12, tela) == pytest.approx(esperado)


def test_bordas_da_sala():
    assert para_pixels(0, 12, 800) == pytest.approx(0)
    assert para_pixels(12, 12, 800) == pytest.approx(800)


def test_funciona_com_outra_largura_de_sala():
    assert para_pixels(2.5, 10, 400) == pytest.approx(100)


def test_rotulo_do_computador_com_falha():
    assert rotulo("Computador", "PC-02", "Falha") == "Computador PC-02, Falha"


def test_rotulo_de_outro_equipamento():
    assert rotulo("Projetor", "PJ-01", "Operacional") == "Projetor PJ-01, Operacional"
