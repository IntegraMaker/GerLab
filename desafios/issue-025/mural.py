"""Microdesafio da Issue #25: o mural de recados.

Escreva sua solução aqui. Troque só as linhas `raise NotImplementedError`.
Cada recado é um dicionário: {"texto": "Mouse falhando", "oculto": False}
"""


def ultimo_visivel(recados):
    """Texto do primeiro recado que não está oculto; None se não houver. Use um for.

    A lista vem do mais novo para o mais antigo.
    Exemplo: [{"texto": "Telefone", "oculto": True}, {"texto": "Teclado", "oculto": False}]
             → "Teclado"
    """
    for recado in recados:
        if not recado["oculto"]:
            return recado["texto"]
    return None


def pode_ver(perfil, recado):
    """True se este perfil pode ver o recado. O oculto, só o "administrador" vê.

    Exemplos: pode_ver("estudante", {"texto": "Oi", "oculto": False})    → True
              pode_ver("estudante", {"texto": "Oi", "oculto": True})     → False
              pode_ver("administrador", {"texto": "Oi", "oculto": True}) → True
    """
    if recado["oculto"]:
        return perfil == "administrador"
    return True
