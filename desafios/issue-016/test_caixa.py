"""Testes do microdesafio da Issue #16. NÃO ALTERE este arquivo."""
import pytest

from caixa import fica_fora, para_restaurar

ITENS = [
    {"nome": "Mouse velho", "exclusao_id": "manha"},   # excluído sozinho, de manhã
    {"nome": "Lab 1", "exclusao_id": "tarde"},         # a sala, à tarde
    {"nome": "PC-01", "exclusao_id": "tarde"},
    {"nome": "Mouse USB", "exclusao_id": "tarde"},
    {"nome": "PC-02", "exclusao_id": "tarde"},
    {"nome": "PC-03", "exclusao_id": None},            # ativo, em outra sala
]


def test_restaura_so_o_que_saiu_junto_com_a_sala():
    assert para_restaurar(ITENS, "tarde") == ["Lab 1", "PC-01", "Mouse USB", "PC-02"]


def test_o_mouse_da_manha_tem_outra_etiqueta():
    assert para_restaurar(ITENS, "manha") == ["Mouse velho"]


def test_etiqueta_que_ninguem_tem_devolve_lista_vazia():
    assert para_restaurar(ITENS, "noite") == []
    assert para_restaurar([], "tarde") == []


@pytest.mark.parametrize("x, y, largura, comprimento, esperado", [
    (10, 6, 5, 5, True),          # cenário da SPEC-03: 12 x 8 reduzida para 5 x 5
    (4.75, 0.25, 5, 5, False),    # dentro
    (5, 5, 5, 5, False),          # exatamente na parede: ainda dentro
    (0.25, 5.25, 5, 5, True),     # só o y passa
    (6.25, 0.25, 5, 5, True),     # só o x passa (o equipamento do Bruno)
])
def test_fica_fora(x, y, largura, comprimento, esperado):
    assert fica_fora(x, y, largura, comprimento) is esperado
