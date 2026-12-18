"""Modelo Periférico (SPEC-03 RF-007, §5; Issue #16, Etapa 2).

- Vinculado a exatamente um equipamento; fica na sala dele (por isso não guarda sala).
- Não tem status próprio (RF-007).
"""
from app.domain.exclusao import ExclusaoLogicaMixin
from app.extensions import db

NOME_MAX = 60


class Periferico(ExclusaoLogicaMixin, db.Model):
    __tablename__ = "periferico"

    id = db.Column(db.Integer, primary_key=True)
    equipamento_id = db.Column(db.Integer, db.ForeignKey("equipamento.id"), nullable=False,
                               index=True)
    categoria_id = db.Column(db.Integer, db.ForeignKey("categoria.id"), nullable=False, index=True)
    nome = db.Column(db.String(NOME_MAX), nullable=False)

    equipamento = db.relationship("Equipamento")
    categoria = db.relationship("Categoria")

    def __repr__(self):
        return f"<Periferico {self.id} {self.nome}>"
