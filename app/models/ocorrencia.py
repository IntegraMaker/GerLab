"""Modelo Ocorrência (SPEC-06 RF-015; Issue #25): um recado sobre um equipamento.

- Não muda o status do equipamento.
- Ocultar é a exclusão lógica (RN-002): `deleted_at` e `deleted_by` dizem quando e quem,
  e as consultas comuns já não trazem a ocorrência.
- A foto guarda só o nome aleatório criado por app/services/imagens.py (ou nada).
"""
from datetime import datetime, timezone

from app.domain.exclusao import INCLUIR_EXCLUIDOS, ExclusaoLogicaMixin
from app.extensions import db
from app.models.periferico import Periferico


def _agora_utc():
    return datetime.now(timezone.utc)


class Ocorrencia(ExclusaoLogicaMixin, db.Model):
    __tablename__ = "ocorrencia"

    id = db.Column(db.Integer, primary_key=True)
    equipamento_id = db.Column(db.Integer, db.ForeignKey("equipamento.id"), nullable=False,
                               index=True)
    periferico_id = db.Column(db.Integer, db.ForeignKey("periferico.id"), nullable=True)
    autor_id = db.Column(db.Integer, db.ForeignKey("usuario.id"), nullable=False)
    criada_em = db.Column(db.DateTime(timezone=True), nullable=False, default=_agora_utc)
    texto = db.Column(db.Text, nullable=False)
    foto = db.Column(db.String(40), nullable=True, index=True)
    justificativa_ocultacao = db.Column(db.Text, nullable=True)

    equipamento = db.relationship("Equipamento")
    autor = db.relationship("Usuario", foreign_keys=[autor_id])
    ocultada_por = db.relationship("Usuario", foreign_keys="Ocorrencia.deleted_by")

    @property
    def periferico(self):
        """O periférico afetado, mesmo que já excluído: o recado antigo não perde o nome dele.
        (Numa relationship, o filtro padrão esconderia os excluídos.)"""
        if self.periferico_id is None:
            return None
        return db.session.get(Periferico, self.periferico_id,
                              execution_options={INCLUIR_EXCLUIDOS: True})

    def __repr__(self):
        return f"<Ocorrencia {self.id} equipamento={self.equipamento_id}>"
