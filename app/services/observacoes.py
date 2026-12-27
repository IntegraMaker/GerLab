"""Editar as observações da sala ou do equipamento (SPEC-05 RF-013, UC11; Issue #23).

Não faz commit: a rota confirma a mudança e o log juntos (SPEC-01 RF-016).
Quem pode usar (Servidor e Administrador) é conferido na rota, pelo @exige.
"""
from flask import current_app

from app.domain import texto_rico
from app.domain.auditoria import registrar_evento


def salvar(autor, item, texto):
    """`item`: Sala ou Equipamento. Devolve a mensagem de erro, ou None."""
    # O navegador manda a quebra de linha como dois caracteres; conta como um.
    texto = (texto or "").replace("\r\n", "\n").strip()
    maximo = current_app.config["OBSERVACAO_MAX_CARACTERES"]
    if len(texto) > maximo:
        return (f"As observações podem ter no máximo {maximo} caracteres, contando as marcas de "
                f"formatação. O texto enviado tem {len(texto)}.")

    limpo = texto_rico.limpar(texto)
    if limpo == item.observacoes:
        return None   # nada mudou: nada a registrar
    anterior = item.observacoes
    item.observacoes = limpo
    registrar_evento(autor, type(item).__name__, item.id, "EDITAR_OBSERVACOES",
                     anterior={"observacoes": anterior}, novo={"observacoes": limpo})
    return None
