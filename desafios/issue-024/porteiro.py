"""Microdesafio da Issue #24: o porteiro dos status.

Escreva sua solução aqui. Troque só as linhas `raise NotImplementedError`.
"""

# Cada linha é uma mudança permitida: (de, para)
TABELA = [
    ("verde", "vermelho"),
    ("vermelho", "verde"),
    ("vermelho", "amarelo"),
]


def existe_na_tabela(de, para):
    """True se a mudança está em TABELA; False se não está. Use um for.

    Exemplos: existe_na_tabela("verde", "vermelho") → True
              existe_na_tabela("verde", "verde")    → False
    """
    for de_atual, para_novo in TABELA:
        if de_atual == de and para_novo == para:
            return True
    return False


def mudar(pc, novo, versao):
    """Muda o status só se a versão for a atual.

    Exemplo: pc = {"status": "verde", "versao": 5}
             mudar(pc, "vermelho", 4) → 409, e pc não muda
             mudar(pc, "vermelho", 5) → 200, e pc vira {"status": "vermelho", "versao": 6}
    """
    if pc["versao"] == versao and existe_na_tabela(pc["status"], novo):
        pc["status"] = novo
        pc["versao"] += 1
        return 200
    return 409
