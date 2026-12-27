"""Microdesafio da Issue #21: o ícone cabe na sala?

Escreva sua solução aqui. Troque só as linhas `raise NotImplementedError`.
Todas as medidas estão em centímetros.
"""


def metade(lado):
    """Distância do centro até a borda do ícone.

    Exemplo: metade(90) → 45
    """
    distancia = lado / 2
    return distancia


def cabe(x, lado, largura):
    """True se o ícone inteiro cabe na sala; False se passa de alguma parede.

    x: onde está o centro do ícone. Encostar na parede pode.
    Exemplos: cabe(600, 90, 1200) → True
              cabe(1180, 90, 1200) → False   (a borda direita fica em 1225)
    """
    if x - metade(lado) < 0 or x + metade(lado) > largura:
        return False
    return True
