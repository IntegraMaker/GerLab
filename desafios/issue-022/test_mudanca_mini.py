"""Testes do microdesafio da Issue #22. NÃO ALTERE este arquivo."""
import pytest

from mudanca import pode_mover, primeiro_livre


@pytest.mark.parametrize("ocupados, esperado", [([1], 2), ([], 1), ([1, 2], 3), ([2], 1)])
def test_devolve_o_primeiro_livre(ocupados, esperado):
    assert primeiro_livre([1, 2, 3], ocupados) == esperado


def test_tudo_ocupado_devolve_none():
    assert primeiro_livre([1, 2, 3], [1, 2, 3]) is None


@pytest.mark.parametrize("nome", ["pc01", "PC01", "Pc01"])
def test_nome_repetido_nao_pode(nome):
    assert pode_mover(nome, ["pc01", "pc03"]) is False


@pytest.mark.parametrize("nome, sala", [("PC02", ["pc01", "pc03"]), ("pc01", [])])
def test_nome_novo_pode(nome, sala):
    assert pode_mover(nome, sala) is True
