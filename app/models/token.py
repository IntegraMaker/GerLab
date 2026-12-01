"""Modelo Token — os links secretos enviados por e-mail (SPEC-02 RF-004 e §5).

Pense numa pulseira de evento: vale uma vez só e tem prazo. O banco guarda
apenas o hash do token; o texto original existe só no link do e-mail.
"""
import enum
from datetime import datetime, timezone

from app.extensions import db


def _agora_utc():
    return datetime.now(timezone.utc)


class TipoToken(enum.Enum):
    CONFIRMACAO = "CONFIRMACAO"
    RECUPERACAO = "RECUPERACAO"   # usado a partir da Issue #11


class Token(db.Model):
    __tablename__ = "token"

    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuario.id"), nullable=False)
    tipo = db.Column(db.Enum(TipoToken, name="tipo_token"), nullable=False)
    token_hash = db.Column(db.String(64), nullable=False, unique=True)   # SHA-256 em hexadecimal
    criado_em = db.Column(db.DateTime(timezone=True), nullable=False, default=_agora_utc)   # ALT-002
    expira_em = db.Column(db.DateTime(timezone=True), nullable=False)
    # Preenchido quando o link é usado OU quando um link mais novo o substitui.
    usado_em = db.Column(db.DateTime(timezone=True), nullable=True)

    usuario = db.relationship("Usuario")

    # No máximo um link em aberto por pessoa e tipo. O próprio banco garante.
    __table_args__ = (
        db.Index(
            "uq_token_em_aberto", "usuario_id", "tipo", unique=True,
            postgresql_where=db.text("usado_em IS NULL"),
        ),
    )

    def __repr__(self):
        # Sem o hash, para ele não aparecer em logs.
        return f"<Token {self.id} usuario={self.usuario_id} {self.tipo.name}>"
