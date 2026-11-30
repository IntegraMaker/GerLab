"""Modelo SolicitacaoAdmin — pedido de perfil Administrador (SPEC-02 RF-003 e §5).

Issue #9: só é registrado no cadastro. A entrada na fila chega na Issue #10
(confirmação da conta) e a decisão do Administrador, na SPEC-09.
"""
import enum

from app.extensions import db


class EstadoSolicitacaoAdmin(enum.Enum):
    AGUARDANDO_CONFIRMACAO = "AGUARDANDO_CONFIRMACAO"   # conta ainda não confirmada: fora da fila
    PENDENTE = "PENDENTE"                               # na fila dos Administradores
    APROVADA = "APROVADA"
    RECUSADA = "RECUSADA"


class SolicitacaoAdmin(db.Model):
    __tablename__ = "solicitacao_admin"

    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuario.id"), nullable=False)
    estado = db.Column(db.Enum(EstadoSolicitacaoAdmin, name="estado_solicitacao_admin"),
                       nullable=False)
    justificativa = db.Column(db.Text, nullable=True)   # obrigatória só na recusa (SPEC-02 §4)
    decidido_por_id = db.Column(db.Integer, db.ForeignKey("usuario.id"), nullable=True)
    decidido_em = db.Column(db.DateTime(timezone=True), nullable=True)

    usuario = db.relationship("Usuario", foreign_keys=[usuario_id])
    decidido_por = db.relationship("Usuario", foreign_keys=[decidido_por_id])

    # RF-003: no máximo um pedido em aberto por pessoa. O próprio banco garante.
    __table_args__ = (
        db.Index(
            "uq_solicitacao_admin_em_aberto", "usuario_id", unique=True,
            postgresql_where=db.text("estado IN ('AGUARDANDO_CONFIRMACAO', 'PENDENTE')"),
        ),
    )

    def __repr__(self):
        return f"<SolicitacaoAdmin {self.id} usuario={self.usuario_id} {self.estado.name}>"
