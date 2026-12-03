"""Microdesafio da Issue #13: a recepcionista das categorias (nome único entre ativas).

Escreva sua solução aqui. Troque só as linhas `raise NotImplementedError`.
"""


def mesmo_nome(a, b):
    """True se os nomes são iguais sem espaços nas pontas e sem diferenciar maiúsculas.

    Exemplos: mesmo_nome("Monitor", " monitor ") -> True;
              mesmo_nome("Monitor", "Mouse") -> False.
    """
    if a.strip().lower() == b.strip().lower():
        return True
    else:
        return False


def nome_livre(nome, categorias):
    """True se nenhuma categoria NÃO excluída da lista tem o mesmo nome.

    Cada categoria é um dicionário: {"nome": "Computador", "excluida": False}.
    Exemplos: nome_livre("Webcam", []) -> True;
              nome_livre("computador", [{"nome": "Computador", "excluida": False}]) -> False;
              nome_livre("computador", [{"nome": "Computador", "excluida": True}]) -> True.
    """
    if not categorias:
        return True

    for categoria in categorias:
        if not categoria["excluida"] and mesmo_nome(nome, categoria["nome"]):
            return False

    return True
