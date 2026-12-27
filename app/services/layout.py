"""Layout (SPEC-05, UC10): mover o equipamento na sala e mudar o tamanho do ícone (RF-009,
ALT-006; Issue #21); mover para outra sala e transferir periférico (RF-010; Issue #22).

Nenhuma função faz commit: a rota confirma a mudança e o log juntos (SPEC-01 RF-016).
Quem pode usar (Servidor e Administrador) é conferido na rota, pelo @exige.
"""
import re
from decimal import Decimal

from sqlalchemy import func

from app.domain import layout as regras
from app.domain.auditoria import registrar_evento
from app.domain.erros import ConflitoDeEstado
from app.extensions import db
from app.models import Equipamento, Periferico, Sala, TamanhoIcone
from app.services import equipamentos, perifericos

MSG_POSICAO = "Informe X e Y em metros, com no máximo duas casas decimais (ex.: 3,5)."
MSG_TAMANHO = "Escolha um tamanho: Pequeno, Médio ou Grande."
MSG_FORA = "Não foi possível: o ícone passaria da parede da sala. Nada mudou."

MSG_ESCOLHA_SALA = "Escolha a sala de destino."
MSG_SALA_INDISPONIVEL = "Esta sala não está mais disponível como destino. Escolha outra."
MSG_SEM_LUGAR = ("Não há lugar livre automático nesta sala para um ícone deste tamanho. "
                 "Informe a posição.")
MSG_ESCOLHA_EQUIPAMENTO = "Escolha o equipamento de destino."
MSG_EQUIPAMENTO_INDISPONIVEL = "Este equipamento não está mais disponível. Escolha outro."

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


def travar(equipamento_id, destino_id=None):
    """Trava a sala do equipamento (e a de destino, se houver) e o equipamento até o commit.
    Devolve o equipamento com os dados mais novos; None se não existe mais.

    Com a sala travada, duas pessoas não ocupam o mesmo lugar ao mesmo tempo.
    """
    equipamento = db.session.get(Equipamento, equipamento_id)
    if equipamento is None:
        return None
    sala_id = equipamento.sala_id
    # Sempre a sala de menor id primeiro: duas mudanças em sentidos opostos (A→B e B→A)
    # não ficam uma esperando a outra. O equipamento vem depois, como ao excluir a sala.
    for item_id in sorted({sala_id, destino_id or sala_id}):
        _reler(Sala, item_id)
    equipamento = _reler(Equipamento, equipamento_id)
    if equipamento is None or equipamento.excluido or equipamento.sala.excluido:
        return None
    if equipamento.sala_id != sala_id:   # mudou de sala enquanto esperávamos
        raise ConflitoDeEstado
    return equipamento


def posicionar(autor, equipamento, x, y, tamanho):
    """Muda posição e/ou tamanho do equipamento já travado. Devolve a mensagem de erro, ou None."""
    if (equipamento.pos_x, equipamento.pos_y, equipamento.tamanho) == (x, y, tamanho):
        return None   # nada mudou: nada a registrar
    erro = _motivo_de_recusa(equipamento, equipamento.sala, x, y, tamanho)
    if erro:
        return erro

    mudou_de_lugar = (equipamento.pos_x, equipamento.pos_y) != (x, y)
    antes = equipamentos.retrato(equipamento)
    equipamento.pos_x, equipamento.pos_y, equipamento.tamanho = x, y, tamanho
    registrar_evento(autor, "Equipamento", equipamento.id,
                     "MOVER" if mudou_de_lugar else "MUDAR_TAMANHO",
                     anterior=antes, novo=equipamentos.retrato(equipamento))
    return None


# --- Outra sala (Issue #22) ----------------------------------------------------------

def salas_de_destino(equipamento):
    """Salas ativas, menos a atual e as que já estão no limite de equipamentos (RF-010)."""
    ativos = (db.select(func.count(Equipamento.id))
              .where(Equipamento.sala_id == Sala.id, Equipamento.deleted_at.is_(None))
              .correlate(Sala).scalar_subquery())
    return db.session.execute(
        db.select(Sala).where(Sala.id != equipamento.sala_id,
                              ativos < equipamentos.limite_por_sala())
        .order_by(func.lower(Sala.bloco), func.lower(Sala.nome))
    ).scalars().all()


def mudar_de_sala(autor, equipamento, destino_id, x="", y=""):
    """Leva o equipamento já travado (com `destino_id`) para outra sala, sem mudar o tamanho.

    Sem X e Y, vai para o primeiro lugar livre. Os periféricos vão junto porque estão
    ligados ao equipamento, e não à sala; o histórico também.
    Devolve (erro, pedir_posicao): pedir_posicao diz se a tela deve mostrar X e Y.
    """
    destino = next((s for s in salas_de_destino(equipamento) if s.id == destino_id), None)
    if destino is None:
        return MSG_SALA_INDISPONIVEL, False
    if equipamentos.nome_em_uso(destino.id, equipamento.nome):   # ALT-009
        return (f"Já existe um equipamento chamado “{equipamento.nome}” em {destino.nome} "
                f"({destino.bloco}). Um Administrador precisa trocar o nome de um dos dois "
                "antes da mudança."), False

    if x.strip() or y.strip():
        novo_x, novo_y = _metros(x), _metros(y)
        if novo_x is None or novo_y is None:
            return MSG_POSICAO, True
        erro = _motivo_de_recusa(equipamento, destino, novo_x, novo_y, equipamento.tamanho)
        if erro:
            return erro, True
    else:
        lugar = equipamentos.primeira_celula_livre(
            destino.largura_m, destino.comprimento_m, equipamentos.lugares_ocupados(destino),
            equipamento.tamanho.metros)
        if lugar is None:
            return MSG_SEM_LUGAR, True
        novo_x, novo_y = lugar

    antes = equipamentos.retrato(equipamento)
    equipamento.sala = destino
    equipamento.sala_id = destino.id
    equipamento.pos_x, equipamento.pos_y = novo_x, novo_y
    registrar_evento(autor, "Equipamento", equipamento.id, "MOVER",
                     anterior=antes, novo=equipamentos.retrato(equipamento))
    return None, False


def equipamentos_de_destino(periferico):
    """[(sala, [equipamentos])] ativos para onde o periférico pode ir, menos o atual."""
    encontrados = db.session.execute(
        db.select(Equipamento).join(Sala, Equipamento.sala_id == Sala.id)
        .where(Equipamento.id != periferico.equipamento_id)
        .order_by(func.lower(Sala.bloco), func.lower(Sala.nome), Sala.id,
                  func.lower(Equipamento.nome), Equipamento.id)
    ).scalars().all()
    grupos = {}
    for equipamento in encontrados:
        grupos.setdefault(equipamento.sala, []).append(equipamento)
    return list(grupos.items())


def transferir_periferico(autor, periferico, destino_id):
    """Liga o periférico a outro equipamento; a sala dele passa a ser a do novo equipamento.

    Devolve a mensagem de erro, ou None.
    """
    origem_id = periferico.equipamento_id
    if destino_id == origem_id:
        return MSG_ESCOLHA_EQUIPAMENTO
    # Equipamentos primeiro (menor id antes) e periférico depois, como na exclusão em cascata.
    travados = {i: _reler(Equipamento, i) for i in sorted({origem_id, destino_id})}
    periferico = _reler(Periferico, periferico.id)
    if periferico is None or periferico.equipamento_id != origem_id:
        raise ConflitoDeEstado   # excluído ou transferido por outra pessoa
    destino = travados[destino_id]
    if destino is None or destino.excluido or destino.sala.excluido:
        return MSG_EQUIPAMENTO_INDISPONIVEL

    antes = _retrato_periferico(periferico)
    periferico.equipamento = destino
    periferico.equipamento_id = destino.id
    registrar_evento(autor, "Periferico", periferico.id, "TRANSFERIR",
                     anterior=antes, novo=_retrato_periferico(periferico))
    return None


# --- Ajudantes ---------------------------------------------------------------------

def _motivo_de_recusa(equipamento, sala, x, y, tamanho):
    """Mensagem se o ícone não pode ficar em (x, y) na sala, ou None."""
    lado = tamanho.metros
    if not regras.cabe_na_sala(x, y, lado, sala.largura_m, sala.comprimento_m):
        return MSG_FORA
    for outro in equipamentos.listar(sala):
        if outro.id != equipamento.id and regras.cobre(
                x, y, lado, outro.pos_x, outro.pos_y, outro.tamanho.metros):
            return f"Não foi possível: o ícone ficaria em cima de “{outro.nome}”. Nada mudou."
    return None


def _retrato_periferico(periferico):
    return {**perifericos.retrato(periferico), "sala_id": periferico.equipamento.sala_id}


def _metros(texto):
    texto = texto.strip()
    return Decimal(texto.replace(",", ".")) if _FORMATO.fullmatch(texto) else None


def _reler(modelo, item_id):
    return db.session.execute(
        db.select(modelo).where(modelo.id == item_id).with_for_update()
        .execution_options(populate_existing=True)
    ).scalar_one_or_none()
