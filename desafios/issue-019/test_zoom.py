"""Testes do microdesafio da Issue #19. NÃO ALTERE este arquivo."""
import pytest

from zoom import gesto, metros_visiveis


def test_sem_zoom_aparece_a_sala_inteira():
    assert metros_visiveis(12, 1) == pytest.approx(12)


@pytest.mark.parametrize("zoom, esperado", [(2, 6), (4, 3), (8, 1.5)])
def test_mais_zoom_mostra_menos_metros(zoom, esperado):
    assert metros_visiveis(12, zoom) == pytest.approx(esperado)


def test_funciona_com_outra_sala():
    assert metros_visiveis(17, 2) == pytest.approx(8.5)


@pytest.mark.parametrize("pixels", [0, 2, 4])
def test_menos_de_5_pixels_e_clique(pixels):
    assert gesto(pixels) == "clique"


@pytest.mark.parametrize("pixels", [5, 30])
def test_5_pixels_ou_mais_e_arrasto(pixels):
    assert gesto(pixels) == "arrasto"
