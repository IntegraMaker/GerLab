"""Dashboard de laboratórios (SPEC-04 RF-022, UC05; Issue #17).

Só leitura: nada aqui grava no banco. Salas e equipamentos excluídos ficam de
fora sozinhos (filtro padrão da exclusão lógica, app/domain/exclusao.py).

Regras (decisões da Issue #17, SPEC-04 §8):
- Um card por sala ativa, com o total e as contagens por status.
- Filtro de bloco: só as salas daquele bloco (sem diferenciar maiúsculas).
- Filtro de status: só as salas com pelo menos um equipamento naquele status.
- Totais do topo = soma dos cards mostrados (acompanham os filtros).
"""
from dataclasses import dataclass, field

from sqlalchemy import func

from app.extensions import db
from app.models import Equipamento, Sala, StatusEquipamento

# Valor do filtro na URL (?status=...) → status do equipamento.
FILTROS_STATUS = {
    "operacional": StatusEquipamento.VERDE,
    "manutencao": StatusEquipamento.AMARELO,
    "falha": StatusEquipamento.VERMELHO,
}


@dataclass
class CardSala:
    sala: Sala
    contagens: dict = field(default_factory=dict)   # {StatusEquipamento: quantidade}

    @property
    def total(self):
        return sum(self.contagens.values())

    def quantidade(self, status):
        return self.contagens.get(status, 0)

    @property
    def pior_status(self):
        """Falha > manutenção > operacional; None se a sala não tem equipamentos."""
        for status in (StatusEquipamento.VERMELHO, StatusEquipamento.AMARELO,
                       StatusEquipamento.VERDE):
            if self.quantidade(status):
                return status
        return None


@dataclass
class Painel:
    cards: list
    existe_sala: bool   # há alguma sala ativa (com ou sem filtro)?

    @property
    def total_salas(self):
        return len(self.cards)

    def total(self, status):
        return sum(card.quantidade(status) for card in self.cards)


def blocos():
    """Blocos das salas ativas, sem repetir, em ordem alfabética (para o filtro)."""
    nomes = db.session.execute(db.select(Sala.bloco)).scalars().all()
    unicos = {}
    for nome in nomes:
        unicos.setdefault(nome.lower(), nome)   # "bloco c" e "Bloco C" contam como um só
    return sorted(unicos.values(), key=str.lower)


def ler_status(valor):
    """Texto do filtro (?status=falha) → StatusEquipamento, ou None (= todos)."""
    return FILTROS_STATUS.get((valor or "").strip().lower())


def montar(bloco=None, status=None):
    """Painel com os cards das salas, já filtrados. `status` é um StatusEquipamento ou None."""
    salas = db.session.execute(
        db.select(Sala).order_by(func.lower(Sala.bloco), func.lower(Sala.nome), Sala.id)
    ).scalars().all()
    existe_sala = bool(salas)
    bloco = (bloco or "").strip().lower()
    if bloco:
        salas = [s for s in salas if s.bloco.lower() == bloco]

    contagens = _contagens_por_sala()
    cards = [CardSala(sala, contagens.get(sala.id, {})) for sala in salas]
    if status is not None:
        cards = [card for card in cards if card.quantidade(status) > 0]
    return Painel(cards=cards, existe_sala=existe_sala)


def _contagens_por_sala():
    """{sala_id: {status: quantidade}} dos equipamentos ativos, numa consulta só."""
    linhas = db.session.execute(
        db.select(Equipamento.sala_id, Equipamento.status, func.count())
        .group_by(Equipamento.sala_id, Equipamento.status)
    ).all()
    contagens = {}
    for sala_id, status, quantidade in linhas:
        contagens.setdefault(sala_id, {})[status] = quantidade
    return contagens
