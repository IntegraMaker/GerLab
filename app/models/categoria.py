"""Modelo Categoria (SPEC-03 RF-028, §5; Issue #13).

Nome único entre as categorias ATIVAS, sem diferenciar maiúsculas: o próprio
banco garante, com um índice único parcial sobre lower(nome).
"""
import enum

from app.domain.exclusao import ExclusaoLogicaMixin
from app.extensions import db

NOME_MAX = 60


class TipoCategoria(enum.Enum):
    EQUIPAMENTO = "EQUIPAMENTO"
    PERIFERICO = "PERIFERICO"


class Categoria(ExclusaoLogicaMixin, db.Model):
    __tablename__ = "categoria"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(NOME_MAX), nullable=False)
    tipo = db.Column(db.Enum(TipoCategoria, name="tipo_categoria"), nullable=False)
    icone = db.Column(db.String(40), nullable=False)   # ex.: "pc-display" (app/domain/icones.py)

    __table_args__ = (
        db.Index(
            "uq_categoria_nome_ativa", db.text("lower(nome)"), unique=True,
            postgresql_where=db.text("deleted_at IS NULL"),
        ),
    )

    def __repr__(self):
        return f"<Categoria {self.id} {self.nome} {self.tipo.name}>"
