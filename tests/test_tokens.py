"""Testes da Issue #10 (P-010), Etapa 1: tokens de uso único."""
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Perfil, TipoToken, Token, Usuario
from app.services.tokens import (
    SituacaoToken, conferir_token, criar_token, gastar_token, pode_enviar,
)

T0 = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
CONF, REC = TipoToken.CONFIRMACAO, TipoToken.RECUPERACAO


@pytest.fixture
def ana(banco):
    usuario = Usuario(nome="Ana", email="ana@ifpb.edu.br", perfil=Perfil.SERVIDOR,
                      ativo=True, confirmado=False)
    usuario.definir_senha("Segredo123")
    banco.session.add(usuario)
    banco.session.commit()
    return usuario


def _situacao(texto, tipo=CONF, agora=T0):
    return conferir_token(texto, tipo, agora=agora)[0]


def test_token_novo_vale_e_pertence_ao_usuario(banco, ana):
    texto = criar_token(ana, CONF, agora=T0)
    situacao, token = conferir_token(texto, CONF, agora=T0)
    assert situacao is SituacaoToken.VALIDO and token.usuario == ana
    assert token.criado_em == T0


def test_banco_guarda_so_o_hash(banco, ana):
    texto = criar_token(ana, CONF, agora=T0)
    token = banco.session.execute(banco.select(Token)).scalar_one()
    assert texto != token.token_hash and texto not in repr(token)
    assert len(token.token_hash) == 64


def test_token_gasto_nao_vale_de_novo(banco, ana):
    texto = criar_token(ana, CONF, agora=T0)
    gastar_token(conferir_token(texto, CONF, agora=T0, travar=True)[1], agora=T0)
    assert _situacao(texto) is SituacaoToken.INVALIDO


@pytest.mark.parametrize("tipo, horas", [(CONF, 24), (REC, 1)])
def test_prazo_de_cada_tipo(banco, ana, tipo, horas):
    texto = criar_token(ana, tipo, agora=T0)
    fim = T0 + timedelta(hours=horas)
    assert _situacao(texto, tipo, fim - timedelta(seconds=1)) is SituacaoToken.VALIDO
    assert _situacao(texto, tipo, fim) is SituacaoToken.EXPIRADO


def test_token_de_25_horas_esta_expirado(banco, ana):
    texto = criar_token(ana, CONF, agora=T0)
    assert _situacao(texto, agora=T0 + timedelta(hours=25)) is SituacaoToken.EXPIRADO


@pytest.mark.parametrize("texto", ["", None, "nao-existe", "ção"])
def test_token_desconhecido_e_invalido(banco, texto):
    assert conferir_token(texto, CONF) == (SituacaoToken.INVALIDO, None)


def test_token_de_um_tipo_nao_serve_para_o_outro(banco, ana):
    assert _situacao(criar_token(ana, CONF, agora=T0), REC) is SituacaoToken.INVALIDO


def test_token_novo_invalida_o_anterior_do_mesmo_tipo(banco, ana):
    antigo = criar_token(ana, CONF, agora=T0)
    recuperacao = criar_token(ana, REC, agora=T0)
    novo = criar_token(ana, CONF, agora=T0)
    assert _situacao(antigo) is SituacaoToken.INVALIDO
    assert _situacao(novo) is SituacaoToken.VALIDO
    assert _situacao(recuperacao, REC) is SituacaoToken.VALIDO


def test_token_expirado_e_trocado_vira_invalido(banco, ana):
    antigo = criar_token(ana, CONF, agora=T0)
    depois = T0 + timedelta(hours=25)
    criar_token(ana, CONF, agora=depois)
    assert _situacao(antigo, agora=depois) is SituacaoToken.INVALIDO


def test_envio_no_maximo_um_por_minuto(banco, ana):
    assert pode_enviar(ana, CONF, agora=T0)
    criar_token(ana, CONF, agora=T0)
    assert not pode_enviar(ana, CONF, agora=T0 + timedelta(seconds=59))
    assert pode_enviar(ana, CONF, agora=T0 + timedelta(seconds=60))
    assert pode_enviar(ana, REC, agora=T0)   # o limite é separado por tipo


def test_banco_recusa_dois_tokens_em_aberto(banco, ana):
    criar_token(ana, CONF, agora=T0)
    banco.session.add(Token(usuario_id=ana.id, tipo=CONF, token_hash="x" * 64,
                            expira_em=T0 + timedelta(hours=1)))
    with pytest.raises(IntegrityError):
        banco.session.flush()
    banco.session.rollback()


def test_sem_commit_proprio(banco, ana):
    criar_token(ana, CONF, agora=T0)
    banco.session.rollback()
    assert banco.session.execute(banco.select(Token)).first() is None
