"""Testes do microdesafio da Issue #12. NÃO ALTERE este arquivo."""
import pytest

from porta import pulseira, responder_pedido


@pytest.mark.parametrize("usuario_id, versao, esperado", [
    (7, 1, "7:1"), (7, 2, "7:2"), (15, 3, "15:3"),
])
def test_pulseira_no_formato_id_versao(usuario_id, versao, esperado):
    assert pulseira(usuario_id, versao) == esperado


@pytest.mark.parametrize("perfil", ["ESTUDANTE", "ADMINISTRADOR"])
@pytest.mark.parametrize("ultimo_estado", [None, "PENDENTE", "RECUSADA"])
def test_quem_nao_e_servidor_recebe_403(perfil, ultimo_estado):
    assert responder_pedido(perfil, ultimo_estado) == 403


def test_servidor_com_pedido_pendente_recebe_409():
    assert responder_pedido("SERVIDOR", "PENDENTE") == 409


@pytest.mark.parametrize("ultimo_estado", [None, "RECUSADA"])
def test_servidor_sem_pedido_em_aberto_pode_pedir(ultimo_estado):
    assert responder_pedido("SERVIDOR", ultimo_estado) == "OK"
