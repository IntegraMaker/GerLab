"""Testes do microdesafio da Issue #17. NÃO ALTERE este arquivo."""
from placar import contar, salas_com

SALAS = [
    {"nome": "Lab 1", "contagem": {"VERDE": 2, "AMARELO": 1, "VERMELHO": 1}},
    {"nome": "Lab 2", "contagem": {"VERDE": 3, "AMARELO": 0, "VERMELHO": 0}},
    {"nome": "Lab 3", "contagem": {"VERDE": 0, "AMARELO": 0, "VERMELHO": 0}},   # sala vazia
]


def test_contar_uma_sala_com_varios_status():
    assert contar(["VERDE", "VERDE", "AMARELO", "VERMELHO"]) == {
        "VERDE": 2, "AMARELO": 1, "VERMELHO": 1}


def test_contar_sempre_tem_as_tres_chaves():
    assert contar(["VERDE", "VERDE", "VERDE"]) == {"VERDE": 3, "AMARELO": 0, "VERMELHO": 0}


def test_contar_sala_vazia():
    assert contar([]) == {"VERDE": 0, "AMARELO": 0, "VERMELHO": 0}


def test_filtro_falha_mostra_so_a_sala_com_falha():
    assert salas_com(SALAS, "VERMELHO") == ["Lab 1"]


def test_filtro_operacional_mostra_as_salas_com_verde_na_ordem():
    assert salas_com(SALAS, "VERDE") == ["Lab 1", "Lab 2"]


def test_sala_vazia_nunca_aparece_e_sem_resultado_devolve_lista_vazia():
    assert salas_com(SALAS[2:], "VERDE") == []
    assert salas_com([], "AMARELO") == []
