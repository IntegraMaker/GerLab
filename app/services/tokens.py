"""Links secretos de uso único (SPEC-02 RF-004, Issue #10).

Nenhuma função faz commit: o token é gravado junto com a ação que o gerou.
`agora` só é passado nos testes ("relógio simulado").
"""
import enum
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from flask import current_app

from app.extensions import db
from app.models import TipoToken, Token, Usuario

_VALIDADE_NO_CONFIG = {
    TipoToken.CONFIRMACAO: "TOKEN_CONFIRMACAO_HORAS",
    TipoToken.RECUPERACAO: "TOKEN_RECUPERACAO_HORAS",
}


class SituacaoToken(enum.Enum):
    VALIDO = "VALIDO"
    EXPIRADO = "EXPIRADO"   # passou do prazo: a tela oferece reenviar
    INVALIDO = "INVALIDO"   # não existe, já foi usado ou foi trocado por um mais novo


def _agora_ou(agora):
    return agora or datetime.now(timezone.utc)


def _hash(texto):
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def _travar(usuario):
    """Faz pedidos simultâneos da mesma pessoa esperarem a vez (até o commit)."""
    db.session.execute(db.select(Usuario.id).filter_by(id=usuario.id).with_for_update())


def criar_token(usuario, tipo, agora=None):
    """Cria um token e devolve o TEXTO (só existe aqui). Invalida o anterior do mesmo tipo."""
    agora = _agora_ou(agora)
    db.session.flush()   # garante que um usuário recém-criado já tem id
    _travar(usuario)
    db.session.execute(
        db.update(Token)
        .where(Token.usuario_id == usuario.id, Token.tipo == tipo, Token.usado_em.is_(None))
        .values(usado_em=agora)
    )
    texto = secrets.token_urlsafe(32)
    horas = current_app.config[_VALIDADE_NO_CONFIG[tipo]]
    db.session.add(Token(usuario_id=usuario.id, tipo=tipo, token_hash=_hash(texto),
                         criado_em=agora, expira_em=agora + timedelta(hours=horas)))
    db.session.flush()
    return texto


def pode_enviar(usuario, tipo, agora=None):
    """False se o último link deste tipo foi criado há menos de 1 minuto."""
    agora = _agora_ou(agora)
    _travar(usuario)   # dois cliques ao mesmo tempo não passam juntos
    ultimo = db.session.execute(
        db.select(db.func.max(Token.criado_em)).filter_by(usuario_id=usuario.id, tipo=tipo)
    ).scalar()
    espera = timedelta(seconds=current_app.config["REENVIO_LINK_SEGUNDOS"])
    return ultimo is None or agora - ultimo >= espera


def conferir_token(texto, tipo, agora=None, travar=False):
    """Devolve (SituacaoToken, token ou None). Só confere: não gasta o token.

    Para gastar em seguida, use travar=True: dois envios ao mesmo tempo
    não conseguem usar o mesmo link.
    """
    consulta = db.select(Token).filter_by(token_hash=_hash(texto or ""), tipo=tipo)
    if travar:
        consulta = consulta.with_for_update().execution_options(populate_existing=True)
    token = db.session.execute(consulta).scalar_one_or_none()

    if token is None or token.usado_em is not None:
        return SituacaoToken.INVALIDO, None
    if _agora_ou(agora) >= token.expira_em:
        return SituacaoToken.EXPIRADO, token
    return SituacaoToken.VALIDO, token


def gastar_token(token, agora=None):
    token.usado_em = _agora_ou(agora)
