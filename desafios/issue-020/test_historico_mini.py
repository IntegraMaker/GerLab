"""Testes do microdesafio da Issue #20. NÃO ALTERE este arquivo."""
import pytest

from historico import mais_recente_primeiro, pode_ver


def test_datas_fora_de_ordem():
    datas = ["2026-12-10", "2026-12-20", "2026-12-15"]
    assert mais_recente_primeiro(datas) == ["2026-12-20", "2026-12-15", "2026-12-10"]


def test_anos_diferentes():
    assert mais_recente_primeiro(["2025-12-31", "2026-01-01"]) == ["2026-01-01", "2025-12-31"]


def test_lista_vazia():
    assert mais_recente_primeiro([]) == []


@pytest.mark.parametrize("perfil", ["ESTUDANTE", "SERVIDOR", "ADMINISTRADOR"])
def test_equipamento_ativo_todos_veem(perfil):
    assert pode_ver(False, perfil) is True


@pytest.mark.parametrize("perfil", ["ESTUDANTE", "SERVIDOR"])
def test_excluido_estudante_e_servidor_nao_veem(perfil):
    assert pode_ver(True, perfil) is False


def test_excluido_administrador_ve():
    assert pode_ver(True, "ADMINISTRADOR") is True
