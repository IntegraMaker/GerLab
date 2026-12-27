"""Microdesafio da Issue #22: mudança de sala em miniatura.

Escreva sua solução aqui. Troque só as linhas `raise NotImplementedError`.
"""


def primeiro_livre(lugares, ocupados):
    """O primeiro lugar que não está ocupado, ou None se não houver nenhum.

    Exemplos: primeiro_livre([1, 2, 3], [1]) → 2
              primeiro_livre([1, 2], [1, 2]) → None
    """
    for lugar in lugares:
        if lugar not in ocupados:
            return lugar
    return None


def pode_mover(nome, nomes_na_sala):
    """False se o nome já existe na sala; True se não existe.

    Maiúsculas não fazem diferença. `nomes_na_sala` já vem em minúsculas.
    Exemplos: pode_mover("PC01", ["pc01"]) → False
              pode_mover("PC02", ["pc01"]) → True
    """
    if nome.lower() in nomes_na_sala:
        return False
    return True
