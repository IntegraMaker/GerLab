"""Testes da Issue #10 (P-010), Etapa 2: confirmar a conta, reenviar e avisar."""
import re
from datetime import datetime, timedelta, timezone

import pytest

from app.models import (
    EmailPendente, EstadoSolicitacaoAdmin, Notificacao, Perfil, SolicitacaoAdmin,
    TentativaLogin, TipoToken, Token, Usuario,
)
from app.services.autenticacao import ResultadoLogin, autenticar
from app.services.cadastro import cadastrar
from app.services.confirmacao import (
    ResultadoConfirmacao as R, confirmar_conta, enviar_confirmacao, reenviar_por_link_expirado,
)
from app.services.tokens import criar_token

T0 = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
SENHA, IP = "Segredo123", "10.0.0.1"


def _usuario(banco, email="ana@ifpb.edu.br", perfil=Perfil.SERVIDOR, ativo=True, confirmado=False):
    usuario = Usuario(nome=email.split("@")[0], email=email, perfil=perfil,
                      ativo=ativo, confirmado=confirmado)
    usuario.definir_senha(SENHA)
    banco.session.add(usuario)
    banco.session.commit()
    return usuario


@pytest.fixture
def ana(banco):
    return _usuario(banco)


def _link(usuario, agora=T0):
    return criar_token(usuario, TipoToken.CONFIRMACAO, agora=agora)


def _confirmar(texto, senha=SENHA, agora=T0):
    return confirmar_conta(texto, senha, IP, agora=agora)


def _todos(banco, modelo):
    return banco.session.execute(banco.select(modelo).order_by(modelo.id)).scalars().all()


def _pedido(banco, usuario, estado=EstadoSolicitacaoAdmin.AGUARDANDO_CONFIRMACAO):
    pedido = SolicitacaoAdmin(usuario=usuario, estado=estado)
    banco.session.add(pedido)
    banco.session.commit()
    return pedido


# --- Confirmar ---

def test_link_e_senha_certos_confirmam_e_gastam_o_link(banco, ana):
    texto = _link(ana)
    assert autenticar(ana.email, SENHA, IP)[0] is ResultadoLogin.NAO_CONFIRMADA
    assert _confirmar(texto) is R.OK
    banco.session.commit()
    assert ana.confirmado
    assert autenticar(ana.email, SENHA, IP)[0] is ResultadoLogin.OK
    assert _confirmar(texto) is R.INVALIDO


@pytest.mark.parametrize("senha", ["Errada123", "", None])
def test_senha_errada_nao_confirma_nem_gasta_o_link(banco, ana, senha):
    texto = _link(ana)
    assert _confirmar(texto, senha) is R.SENHA_ERRADA
    assert not ana.confirmado
    assert _confirmar(texto) is R.OK


def test_cinco_senhas_erradas_bloqueiam_ate_a_senha_certa(banco, ana):
    texto = _link(ana)
    for _ in range(5):
        assert _confirmar(texto, "Errada123") is R.SENHA_ERRADA
    assert _confirmar(texto) is R.BLOQUEADO and not ana.confirmado
    # É o mesmo bloqueio do login.
    assert autenticar(ana.email, SENHA, IP, agora=T0)[0] is ResultadoLogin.BLOQUEADO
    assert len(_todos(banco, TentativaLogin)) == 5
    assert _confirmar(texto, agora=T0 + timedelta(minutes=15)) is R.OK


def test_link_de_25_horas_esta_expirado_e_nao_confirma(banco, ana):
    texto = _link(ana)
    assert _confirmar(texto, agora=T0 + timedelta(hours=25)) is R.EXPIRADO
    assert not ana.confirmado


def test_link_desconhecido_ou_de_recuperacao_e_invalido(banco, ana):
    recuperacao = criar_token(ana, TipoToken.RECUPERACAO, agora=T0)
    assert _confirmar("nao-existe") is R.INVALIDO
    assert _confirmar(recuperacao) is R.INVALIDO
    assert not ana.confirmado


def test_conta_desativada_nao_e_confirmada(banco, ana):
    texto = _link(ana)
    ana.ativo = False
    banco.session.commit()
    assert _confirmar(texto) is R.INVALIDO and not ana.confirmado


def test_sem_commit_proprio(banco, ana):
    texto = _link(ana)
    banco.session.commit()
    _confirmar(texto)
    banco.session.rollback()
    assert not ana.confirmado and _confirmar(texto) is R.OK


# --- Pedido de Administrador ---

def test_pedido_vira_pendente_e_administradores_ativos_sao_avisados(banco, ana):
    pedido = _pedido(banco, ana)
    admins = [_usuario(banco, f"adm{n}@ifpb.edu.br", Perfil.ADMINISTRADOR, confirmado=True)
              for n in (1, 2)]
    _usuario(banco, "inativo@ifpb.edu.br", Perfil.ADMINISTRADOR, ativo=False, confirmado=True)
    _usuario(banco, "servidor@ifpb.edu.br", confirmado=True)

    assert _confirmar(_link(ana)) is R.OK
    banco.session.commit()

    assert pedido.estado is EstadoSolicitacaoAdmin.PENDENTE
    assert ana.perfil is Perfil.SERVIDOR
    avisos = _todos(banco, Notificacao)
    assert {a.destinatario_id for a in avisos} == {a.id for a in admins} and len(avisos) == 2
    assert all(ana.nome in a.texto for a in avisos)


def test_sem_pedido_nao_ha_aviso(banco, ana):
    _usuario(banco, "adm@ifpb.edu.br", Perfil.ADMINISTRADOR, confirmado=True)
    assert _confirmar(_link(ana)) is R.OK
    assert _todos(banco, Notificacao) == []


def test_senha_errada_nao_ativa_o_pedido(banco, ana):
    pedido = _pedido(banco, ana)
    _usuario(banco, "adm@ifpb.edu.br", Perfil.ADMINISTRADOR, confirmado=True)
    _confirmar(_link(ana), "Errada123")
    assert pedido.estado is EstadoSolicitacaoAdmin.AGUARDANDO_CONFIRMACAO
    assert _todos(banco, Notificacao) == []


# --- Envio e reenvio ---

def _texto_do_link(email):
    return re.search(r"/confirmar/(\S+)", email.corpo).group(1)


def test_cadastro_envia_link_que_funciona(banco):
    cadastrar("Ana", "ana", "ifpb.edu.br", SENHA, SENHA)
    banco.session.commit()
    (email,) = _todos(banco, EmailPendente)
    assert confirmar_conta(_texto_do_link(email), SENHA, IP) is R.OK


def test_endereco_do_link_vem_do_config(banco, app, ana):
    app.config["APP_URL"] = "https://gerlab.exemplo/"
    with app.test_request_context(headers={"Host": "site-falso.com"}):
        enviar_confirmacao(ana, agora=T0)
    (email,) = _todos(banco, EmailPendente)
    assert "https://gerlab.exemplo/confirmar/" in email.corpo
    assert "site-falso" not in email.corpo


def test_segundo_envio_em_menos_de_um_minuto_e_recusado(banco, ana):
    assert enviar_confirmacao(ana, agora=T0)
    assert not enviar_confirmacao(ana, agora=T0 + timedelta(seconds=59))
    assert len(_todos(banco, EmailPendente)) == len(_todos(banco, Token)) == 1
    assert enviar_confirmacao(ana, agora=T0 + timedelta(seconds=60))


def test_recadastro_em_menos_de_um_minuto_nao_envia_outro_e_mantem_o_link(banco):
    for _ in range(2):
        assert cadastrar("Ana", "ana", "ifpb.edu.br", SENHA, SENHA) is None
        banco.session.commit()
    (email,) = _todos(banco, EmailPendente)
    assert confirmar_conta(_texto_do_link(email), SENHA, IP) is R.OK


@pytest.mark.parametrize("ativo, confirmado", [(False, False), (True, True)])
def test_conta_desativada_ou_confirmada_nao_recebe_link(banco, ativo, confirmado):
    usuario = _usuario(banco, ativo=ativo, confirmado=confirmado)
    assert not enviar_confirmacao(usuario, agora=T0)
    assert _todos(banco, EmailPendente) == [] and _todos(banco, Token) == []


def test_link_expirado_pede_outro_e_o_novo_funciona(banco, ana):
    velho, depois = _link(ana), T0 + timedelta(hours=25)
    assert reenviar_por_link_expirado(velho, agora=depois)
    (email,) = _todos(banco, EmailPendente)
    assert _confirmar(velho, agora=depois) is R.INVALIDO
    assert _confirmar(_texto_do_link(email), agora=depois) is R.OK


def test_so_link_expirado_pode_pedir_reenvio(banco, ana):
    valido = _link(ana)
    assert not reenviar_por_link_expirado(valido, agora=T0 + timedelta(minutes=5))
    assert not reenviar_por_link_expirado("nao-existe", agora=T0)
    assert _todos(banco, EmailPendente) == []
