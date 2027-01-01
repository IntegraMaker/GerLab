"""Testes do microdesafio da Issue #24. NÃO ALTERE este arquivo."""
import pytest

from porteiro import existe_na_tabela, mudar


@pytest.mark.parametrize("de, para", [
    ("verde", "vermelho"),      # primeira linha da tabela
    ("vermelho", "verde"),      # linha do meio
    ("vermelho", "amarelo"),    # última linha
])
def test_mudanca_que_existe(de, para):
    assert existe_na_tabela(de, para) is True


@pytest.mark.parametrize("de, para", [
    ("verde", "verde"),
    ("amarelo", "vermelho"),
])
def test_mudanca_que_nao_existe(de, para):
    assert existe_na_tabela(de, para) is False


def test_versao_certa_muda_e_soma_um():
    pc = {"status": "verde", "versao": 5}
    assert mudar(pc, "vermelho", 5) == 200
    assert pc == {"status": "vermelho", "versao": 6}


def test_versao_antiga_nao_muda_nada():
    pc = {"status": "verde", "versao": 6}
    assert mudar(pc, "vermelho", 5) == 409
    assert pc == {"status": "verde", "versao": 6}


def test_segundo_pedido_com_a_mesma_versao_e_recusado():
    pc = {"status": "vermelho", "versao": 5}
    assert mudar(pc, "verde", 5) == 200     # Ana
    assert mudar(pc, "verde", 5) == 409     # Bruno
    assert pc["versao"] == 6
