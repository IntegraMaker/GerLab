"""Microdesafio da Issue #23: limpar e trocar.

Escreva sua solução aqui. Troque só as linhas `raise NotImplementedError`.
"""

PERMITIDAS = ["b", "i", "ul", "ol", "li", "a"]


def so_permitidas(marcas):
    """Nova lista só com as marcas que estão em PERMITIDAS, na mesma ordem.

    Exemplo: so_permitidas(["b", "script", "i"]) → ["b", "i"]
    """
    so_permitidas = []
    for marca in marcas:
        if marca in PERMITIDAS:
            so_permitidas.append(marca)
    return so_permitidas

def trocar(item, novo):
    """Troca o texto de item["observacoes"] pelo novo e devolve o texto anterior.

    Exemplo: item = {"observacoes": "antigo"}
             trocar(item, "novo") → "antigo"
             item["observacoes"]  → "novo"
    """
    texto_anterior = item["observacoes"]
    item["observacoes"] = novo
    return texto_anterior
