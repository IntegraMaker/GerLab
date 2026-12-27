"""Testes do microdesafio da Issue #21. NÃO ALTERE este arquivo."""
import pytest

from layout import cabe, metade


@pytest.mark.parametrize("lado, esperado", [(90, 45), (45, 22.5), (135, 67.5)])
def test_metade(lado, esperado):
    assert metade(lado) == esperado


def test_no_meio_da_sala_cabe():
    assert cabe(600, 90, 1200) is True


@pytest.mark.parametrize("x", [45, 1155])
def test_encostado_na_parede_cabe(x):
    assert cabe(x, 90, 1200) is True


@pytest.mark.parametrize("x", [44, 0])
def test_passa_da_parede_da_esquerda(x):
    assert cabe(x, 90, 1200) is False


@pytest.mark.parametrize("x", [1156, 1180])
def test_passa_da_parede_da_direita(x):
    assert cabe(x, 90, 1200) is False
