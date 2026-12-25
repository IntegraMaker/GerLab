"""Microdesafio da Issue #19: zoom e gesto (clique ou arrasto).

Escreva sua solução aqui. Troque só as linhas `raise NotImplementedError`.
"""


def metros_visiveis(largura_sala, zoom):
    """Quantos metros de largura da sala aparecem na tela.

    Exemplo: metros_visiveis(12, 1) -> 12
             metros_visiveis(12, 2) -> 6
    """
    return largura_sala / zoom


def gesto(pixels):
    """Diz se o movimento do mouse foi um clique ou um arrasto.

    Exemplo: gesto(2) -> "clique"
             gesto(30) -> "arrasto"
    """
    if pixels < 5:
        return "clique"
    else:
        return "arrasto"
