"""Microdesafio da Issue #17: o placar dos laboratórios (contar por status e filtrar).

Escreva sua solução aqui. Troque só as linhas `raise NotImplementedError`.
"""


def contar(status_da_sala):
    """Conta os status de uma sala, sempre com as três chaves.

    Exemplo: contar(["VERDE", "VERDE", "VERMELHO"])
             -> {"VERDE": 2, "AMARELO": 0, "VERMELHO": 1}
             contar([]) -> {"VERDE": 0, "AMARELO": 0, "VERMELHO": 0}
    """
    contagem = {"VERDE": 0, "AMARELO": 0, "VERMELHO": 0}
    for status in status_da_sala:
        contagem[status] += 1
    return contagem

def salas_com(salas, status):
    """Nomes das salas com pelo menos um equipamento naquele status, na ordem da lista.

    Exemplo: salas = [{"nome": "Lab 1", "contagem": {"VERDE": 2, "AMARELO": 0, "VERMELHO": 1}},
                      {"nome": "Lab 2", "contagem": {"VERDE": 3, "AMARELO": 0, "VERMELHO": 0}}]
             salas_com(salas, "VERMELHO") -> ["Lab 1"]
             salas_com(salas, "AMARELO") -> []
    """
    nomes = []
    for sala in salas:
        if sala["contagem"][status] > 0:
            nomes.append(sala["nome"])
    return nomes
