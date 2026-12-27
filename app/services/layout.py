"""Mover o equipamento na sala e mudar o tamanho do ícone (SPEC-05 RF-009, UC10, ALT-006; Issue #21).

Nenhuma função faz commit: a rota confirma a mudança e o log juntos (SPEC-01 RF-016).
Quem pode usar (Servidor e Administrador) é conferido na rota, pelo @exige.
"""
import re
from decimal import Decimal

from app.domain import layout as regras
from app.domain.auditoria import registrar_evento
from app.extensions import db
from app.models import Equipamento, Sala, TamanhoIcone
from app.services import equipamentos

MSG_POSICAO = "Informe X e Y em metros, com no máximo duas casas decimais (ex.: 3,5)."
MSG_TAMANHO = "Escolha um tamanho: Pequeno, Médio ou Grande."
MSG_FORA = "Não foi possível: o ícone passaria da parede da sala. Nada mudou."

_FORMATO = re.compile(r"-?[0-9]{1,3}([.,][0-9]{1,2})?")


def ler_pedido(equipamento, x, y, tamanho):
    """Textos enviados → (x, y, tamanho, erro). Campo que não veio (None) fica como está."""
    novo_x = equipamento.pos_x if x is None else _metros(x)
    novo_y = equipamento.pos_y if y is None else _metros(y)
    if novo_x is None or novo_y is None:
        return None, None, None, MSG_POSICAO
    if tamanho is None:
        return novo_x, novo_y, equipamento.tamanho, None
    if tamanho not in TamanhoIcone.__members__:
        return None, None, None, MSG_TAMANHO
    return novo_x, novo_y, TamanhoIcone[tamanho], None


def travar(equipamento_id):
    """Trava a sala e o equipamento até o commit e devolve o equipamento com os dados
    mais novos; None se não existe mais.

    Com a sala travada, duas pessoas não ocupam o mesmo lugar ao mesmo tempo.
    """
    equipamento = db.session.get(Equipamento, equipamento_id)
    if equipamento is None:
        return None
    # Sala primeiro e equipamento depois: a mesma ordem usada ao excluir a sala.
    _reler(Sala, equipamento.sala_id)
    equipamento = _reler(Equipamento, equipamento_id)
    if equipamento is None or equipamento.excluido or equipamento.sala.excluido:
        return None
    return equipamento


def posicionar(autor, equipamento, x, y, tamanho):
    """Muda posição e/ou tamanho do equipamento já travado. Devolve a mensagem de erro, ou None."""
    if (equipamento.pos_x, equipamento.pos_y, equipamento.tamanho) == (x, y, tamanho):
        return None   # nada mudou: nada a registrar
    sala, lado = equipamento.sala, tamanho.metros
    if not regras.cabe_na_sala(x, y, lado, sala.largura_m, sala.comprimento_m):
        return MSG_FORA
    for outro in equipamentos.listar(sala):
        if outro.id != equipamento.id and regras.cobre(
                x, y, lado, outro.pos_x, outro.pos_y, outro.tamanho.metros):
            return f"Não foi possível: o ícone ficaria em cima de “{outro.nome}”. Nada mudou."

    mudou_de_lugar = (equipamento.pos_x, equipamento.pos_y) != (x, y)
    antes = equipamentos.retrato(equipamento)
    equipamento.pos_x, equipamento.pos_y, equipamento.tamanho = x, y, tamanho
    registrar_evento(autor, "Equipamento", equipamento.id,
                     "MOVER" if mudou_de_lugar else "MUDAR_TAMANHO",
                     anterior=antes, novo=equipamentos.retrato(equipamento))
    return None


# --- Ajudantes ---------------------------------------------------------------------

def _metros(texto):
    texto = texto.strip()
    return Decimal(texto.replace(",", ".")) if _FORMATO.fullmatch(texto) else None


def _reler(modelo, item_id):
    return db.session.execute(
        db.select(modelo).where(modelo.id == item_id).with_for_update()
        .execution_options(populate_existing=True)
    ).scalar_one_or_none()
