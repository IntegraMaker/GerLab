"""Microdesafio da Issue #20: histórico em miniatura (ordem e quem pode ver).

Escreva sua solução aqui. Troque só as linhas `raise NotImplementedError`.
"""


def mais_recente_primeiro(datas):
    """As mesmas datas, da mais recente para a mais antiga.

    Exemplo: mais_recente_primeiro(["2026-12-10", "2026-12-20"])
             -> ["2026-12-20", "2026-12-10"]
    """
    return sorted(datas, reverse=True)


def pode_ver(excluido, perfil):
    """True se a pessoa pode ver o histórico; False se não pode.

    Exemplo: pode_ver(False, "ESTUDANTE") -> True    (equipamento ativo)
             pode_ver(True, "ESTUDANTE") -> False    (equipamento excluído)
    """
    if excluido and perfil != "ADMINISTRADOR":
        return False
    else:
        return True
