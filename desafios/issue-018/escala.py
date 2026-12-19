"""Microdesafio da Issue #18: da sala para a tela (metros → pixels e texto do ícone).

Escreva sua solução aqui. Troque só as linhas `raise NotImplementedError`.
"""


def para_pixels(metros, largura_sala, largura_tela):
    """A quantos pixels da borda esquerda o equipamento aparece.

    Exemplo: para_pixels(3, 12, 800) -> 200
             para_pixels(3, 12, 300) -> 75
    """
    parte = largura_tela / largura_sala
    return int(metros * parte)



def rotulo(categoria, nome, status):
    """Texto que o leitor de tela fala ao chegar no ícone.

    Exemplo: rotulo("Computador", "PC-02", "Falha") -> "Computador PC-02, Falha"
    """
    return f"{categoria} {nome}, {status}"
