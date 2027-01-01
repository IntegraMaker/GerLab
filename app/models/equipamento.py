"""Modelo Equipamento (SPEC-03 RF-007, §5; Issue #16).

- Nasce VERDE (RF-007). Depois, só app/domain/transicoes.py muda o status (SPEC-06).
- `versao` aumenta a cada mudança de status: quem agir vendo a antiga recebe 409 (Issue #24).
- Posição (pos_x, pos_y) em metros, a partir do canto da sala: x anda na largura,
  y no comprimento. Numeric(5, 2) guarda o valor exato, como as dimensões da sala.
- `tamanho` é o lado do ícone na planta (ALT-006; Issue #21).
- `foto` guarda só o nome aleatório criado por app/services/imagens.py (ou nada).
"""
import enum
from decimal import Decimal

from app.domain.exclusao import ExclusaoLogicaMixin
from app.extensions import db

NOME_MAX = 60
DESCRICAO_MAX = 500
LOCALIZACAO_MAX = 100   # Decisão P8 (2026-11-24)


class StatusEquipamento(enum.Enum):
    VERDE = "VERDE"         # Operacional
    AMARELO = "AMARELO"     # Em manutenção
    VERMELHO = "VERMELHO"   # Falha


class TamanhoIcone(enum.Enum):
    """Tamanho do ícone na planta (ALT-006): o valor é o lado do quadrado, em metros."""
    PEQUENO = "0.45"
    MEDIO = "0.90"
    GRANDE = "1.35"

    @property
    def metros(self):
        return Decimal(self.value)

    @property
    def rotulo(self):
        return {"PEQUENO": "Pequeno", "MEDIO": "Médio", "GRANDE": "Grande"}[self.name]


ROTULOS_STATUS = {   # SPEC-04 RNF-005: texto + ícone, nunca só a cor
    StatusEquipamento.VERDE: ("Operacional", "check-circle-fill", "success"),
    StatusEquipamento.AMARELO: ("Em manutenção", "wrench", "warning"),
    StatusEquipamento.VERMELHO: ("Falha", "x-square-fill", "danger"),
}


class Equipamento(ExclusaoLogicaMixin, db.Model):
    __tablename__ = "equipamento"

    id = db.Column(db.Integer, primary_key=True)
    sala_id = db.Column(db.Integer, db.ForeignKey("sala.id"), nullable=False, index=True)
    categoria_id = db.Column(db.Integer, db.ForeignKey("categoria.id"), nullable=False, index=True)
    nome = db.Column(db.String(NOME_MAX), nullable=False)
    descricao = db.Column(db.Text, nullable=False, default="")
    observacoes = db.Column(db.Text, nullable=False, default="")
    localizacao = db.Column(db.String(LOCALIZACAO_MAX), nullable=False, default="")
    foto = db.Column(db.String(40), nullable=True)
    pos_x = db.Column(db.Numeric(5, 2), nullable=False)
    pos_y = db.Column(db.Numeric(5, 2), nullable=False)
    tamanho = db.Column(db.Enum(TamanhoIcone, name="tamanho_icone"), nullable=False,
                        default=TamanhoIcone.PEQUENO)
    status = db.Column(db.Enum(StatusEquipamento, name="status_equipamento"), nullable=False,
                       default=StatusEquipamento.VERDE)
    versao = db.Column(db.Integer, nullable=False, default=1)
    # Guardado na exclusão, para a futura restauração (SPEC-03 §5).
    status_antes_exclusao = db.Column(db.Enum(StatusEquipamento, name="status_equipamento"),
                                      nullable=True)

    sala = db.relationship("Sala")
    categoria = db.relationship("Categoria")

    __table_args__ = (
        db.CheckConstraint("pos_x >= 0 AND pos_y >= 0", name="ck_equipamento_posicao"),
    )

    @property
    def rotulo_status(self):
        """(texto, ícone, cor do Bootstrap) do status atual."""
        return ROTULOS_STATUS[self.status]

    def __repr__(self):
        return f"<Equipamento {self.id} {self.nome} {self.status.name}>"
