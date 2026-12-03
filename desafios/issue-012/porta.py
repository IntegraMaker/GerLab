"""Microdesafio da Issue #12: o segurança da porta (403/409) e a pulseira nova.

Escreva sua solução aqui. Troque só as linhas `raise NotImplementedError`.
"""


def pulseira(usuario_id, versao):
    """Texto da pulseira (cookie) no formato "id:versão".

    Exemplos: pulseira(7, 2) -> "7:2"; pulseira(15, 1) -> "15:1".
    """
    if isinstance(usuario_id, int) and isinstance(versao, int):
        return f"{usuario_id}:{versao}"
    else:
        raise ValueError("usuario_id e versao devem ser inteiros")


def responder_pedido(perfil, ultimo_estado):
    """Resposta ao pedido de perfil Administrador.

    Perfil diferente de "SERVIDOR" -> 403 (vem primeiro!).
    Último pedido "PENDENTE" -> 409.
    Senão (None ou "RECUSADA") -> "OK".
    Exemplos: responder_pedido("ESTUDANTE", None) -> 403;
              responder_pedido("SERVIDOR", "PENDENTE") -> 409;
              responder_pedido("SERVIDOR", None) -> "OK".
    """
    if perfil != "SERVIDOR":
        return 403
    elif ultimo_estado == "PENDENTE":
        return 409
    else:
        return "OK"