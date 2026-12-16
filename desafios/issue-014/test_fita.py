"""Testes do microdesafio da Issue #14. NÃO ALTERE este arquivo."""
import pytest

from fita import ler_medida, mesma_sala


@pytest.mark.parametrize("texto, esperado", [
    ("12", 12.0), ("12,5", 12.5), ("7.25", 7.25), (" 100 ", 100.0), ("0,5", 0.5),
])
def test_medidas_validas(texto, esperado):
    assert ler_medida(texto) == esperado


@pytest.mark.parametrize("texto", ["0", "-1", "abc", "100,01", "", "   "])
def test_medidas_invalidas(texto):
    assert ler_medida(texto) is None


def sala(nome, bloco):
    return {"nome": nome, "bloco": bloco}


@pytest.mark.parametrize("b", [
    sala("Lab 1", "Bloco C"), sala("lab 1", "bloco c"), sala("  LAB 1 ", " BLOCO C "),
])
def test_mesma_sala_mesmo_bloco_e_nome(b):
    assert mesma_sala(sala("Lab 1", "Bloco C"), b) is True


@pytest.mark.parametrize("b", [
    sala("Lab 1", "Bloco D"),     # mesmo nome, outro bloco: pode existir
    sala("Lab 2", "Bloco C"),     # mesmo bloco, outro nome
])
def test_salas_diferentes(b):
    assert mesma_sala(sala("Lab 1", "Bloco C"), b) is False
