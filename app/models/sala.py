"""Modelo Sala (SPEC-03 RF-006, §5; Issue #14).

Nome único DENTRO DO BLOCO entre as salas ATIVAS, sem diferenciar maiúsculas
(decisão da Issue #14): o próprio banco garante, com um índice único parcial
sobre (lower(bloco), lower(nome)).

Dimensões em metros com até duas casas: Numeric(5, 2) guarda o valor exato
(sem os arredondamentos de float). Limites > 0 e ≤ 100 conferidos no serviço.
"""
from app.domain.exclusao import ExclusaoLogicaMixin
from app.extensions import db

NOME_MAX = 60
BLOCO_MAX = 30
OBSERVACOES_MAX = 500


class Sala(ExclusaoLogicaMixin, db.Model):
    __tablename__ = "sala"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(NOME_MAX), nullable=False)
    bloco = db.Column(db.String(BLOCO_MAX), nullable=False)
    largura_m = db.Column(db.Numeric(5, 2), nullable=False)
    comprimento_m = db.Column(db.Numeric(5, 2), nullable=False)
    observacoes = db.Column(db.Text, nullable=False, default="")

    __table_args__ = (
        db.Index(
            "uq_sala_bloco_nome_ativa", db.text("lower(bloco)"), db.text("lower(nome)"),
            unique=True, postgresql_where=db.text("deleted_at IS NULL"),
        ),
        db.CheckConstraint("largura_m > 0 AND largura_m <= 100", name="ck_sala_largura"),
        db.CheckConstraint("comprimento_m > 0 AND comprimento_m <= 100", name="ck_sala_comprimento"),
    )

    def __repr__(self):
        return f"<Sala {self.id} {self.bloco}/{self.nome}>"
