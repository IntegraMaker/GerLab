"""Microdesafio da Issue #8: o sino da Ana.

Não apague as linhas prontas. Troque somente cada `raise NotImplementedError`.
"""


def contar_nao_lidas(avisos, pessoa):
    contador = 0
    for aviso in avisos:
        if pessoa == aviso["para"] and not aviso["lido"]:
            contador += 1
    return contador


def marcar_todas(avisos, pessoa):
    """Marca como lidos todos os avisos da pessoa (e só os dela)."""
    for aviso in avisos:
        if aviso["para"] == pessoa:
            aviso["lido"] = True