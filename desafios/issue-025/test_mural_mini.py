"""Testes do microdesafio da Issue #25. NÃO ALTERE este arquivo."""
import pytest

from mural import pode_ver, ultimo_visivel


def _recado(texto, oculto=False):
    return {"texto": texto, "oculto": oculto}


@pytest.mark.parametrize("recados, esperado", [
    ([_recado("A"), _recado("B")], "A"),
    ([_recado("A", True), _recado("B"), _recado("C")], "B"),
    ([_recado("A", True), _recado("B", True), _recado("C")], "C"),
    ([_recado("A", True), _recado("B", True)], None),
    ([], None),
], ids=["primeiro", "segundo", "terceiro", "todos-ocultos", "lista-vazia"])
def test_ultimo_visivel(recados, esperado):
    assert ultimo_visivel(recados) == esperado


@pytest.mark.parametrize("perfil, oculto, esperado", [
    ("estudante", False, True),
    ("estudante", True, False),
    ("servidor", True, False),
    ("administrador", False, True),
    ("administrador", True, True),
])
def test_pode_ver(perfil, oculto, esperado):
    assert pode_ver(perfil, _recado("Oi", oculto)) is esperado
