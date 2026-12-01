"""Microdesafio da Issue #9: a secretaria dos crachás.

Não apague as linhas prontas. Troque somente cada `raise NotImplementedError`.
"""


def prefixo_valido(prefixo):
    """Devolve True se o prefixo não está vazio e não tem @."""
    return prefixo != "" and "@" not in prefixo


def perfil_do_dominio(dominio):
    """Devolve "ESTUDANTE", "SERVIDOR" ou None (domínio desconhecido)."""
    if dominio == "academico.ifpb.edu.br":
        return "ESTUDANTE"
    if dominio == "ifpb.edu.br":
        return "SERVIDOR"
    return None
