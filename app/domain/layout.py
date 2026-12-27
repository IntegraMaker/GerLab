"""Regras de espaço da planta (SPEC-05 RF-009, ALT-006; Issue #21). Só contas, sem banco.

Cada ícone é um quadrado. A posição (x, y) é o CENTRO dele, em metros.
Decisões da Issue #21:
- borda: o ícone inteiro precisa caber na sala;
- vizinhos: precisa sobrar uma folga de 5 cm entre os quadrados.
"""
from decimal import Decimal

FOLGA_M = Decimal("0.05")


def cabe_na_sala(x, y, lado, largura, comprimento):
    """O quadrado inteiro está dentro da sala? (Encostar na parede pode.)"""
    meio = lado / 2
    return meio <= x <= largura - meio and meio <= y <= comprimento - meio


def cobre(x, y, lado, outro_x, outro_y, outro_lado):
    """Os dois quadrados se cobrem, ou ficam a menos de 5 cm um do outro?

    Basta estarem afastados em UMA direção (lado a lado ou um acima do outro).
    Dois ícones Pequenos: 0,45 + 0,05 = 0,5 m entre os centros, a célula da grade.
    """
    minimo = (lado + outro_lado) / 2 + FOLGA_M
    return abs(x - outro_x) < minimo and abs(y - outro_y) < minimo
