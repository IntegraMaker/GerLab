"""Testes da Issue #11 (P-011), Etapa 1: serviço de recuperação de senha."""
import re
from datetime import datetime, timedelta, timezone

import pytest

from app.models import (
    EmailPendente, EstadoSolicitacaoAdmin, Perfil, SolicitacaoAdmin, TipoToken, Token, Usuario,
)
from app.services.autenticacao import ResultadoLogin, autenticar
from app.services.cadastro import cadastrar
from app.services.recuperacao import (
    ResultadoRedefinicao as R, pedir_recuperacao, redefinir_senha, reenviar_por_link_expirado,
)
from app.services.tokens import criar_token

T0 = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)
SENHA, NOVA, IP = "Segredo123", "Novinha456", "10.0.0.1"


def _usuario(banco, email="ana@ifpb.edu.br", ativo=True, confirmado=True):
    usuario = Usuario(nome=email.split("@")[0], email=email, perfil=Perfil.SERVIDOR,
                      ativo=ativo, confirmado=confirmado)
    usuario.definir_senha(SENHA)
    banco.session.add(usuario)
    banco.session.commit()
    return usuario


@pytest.fixture
def ana(banco):
    return _usuario(banco)


def _emails(banco):
    return banco.session.execute(
        banco.select(EmailPendente).order_by(EmailPendente.id)).scalars().all()


def _texto_do_link(email):
    """Tira do corpo do e-mail o texto secreto do link /recuperar/<texto>."""
    achado = re.search(r"/recuperar/(\S+)", email.corpo)
    assert achado, "o e-mail não tem link de recuperação"
    return achado.group(1)


def _pedir(banco, email="ana@ifpb.edu.br", agora=T0):
    pedir_recuperacao(email, agora=agora)
    banco.session.commit()


def _redefinir(texto, senha=NOVA, confirmacao=None, agora=T0):
    return redefinir_senha(texto, senha, senha if confirmacao is None else confirmacao,
                           agora=agora)


# --- Pedir o link ---

def test_email_inexistente_nao_envia_nada_nem_cria_link(banco, ana):
    """Teste obrigatório 1: a tela responde igual e nada sai."""
    assert pedir_recuperacao("ninguem@ifpb.edu.br", agora=T0) is None
    banco.session.commit()
    assert _emails(banco) == []
    assert banco.session.execute(banco.select(Token)).scalars().all() == []


def test_email_existente_recebe_link_de_recuperacao(banco, ana):
    assert pedir_recuperacao("  ANA@ifpb.edu.br ", agora=T0) is None   # mesma resposta
    banco.session.commit()
    (email,) = _emails(banco)
    assert email.destinatario == "ana@ifpb.edu.br"
    assert "http://localhost:5000/recuperar/" in email.corpo
    assert "1 hora" in email.corpo
    token = banco.session.execute(banco.select(Token)).scalar_one()
    assert token.tipo is TipoToken.RECUPERACAO
    assert token.expira_em == T0 + timedelta(hours=1)
    assert _texto_do_link(email) not in token.token_hash   # só o hash fica no banco


def test_conta_desativada_nao_recebe_link(banco):
    _usuario(banco, ativo=False)
    _pedir(banco)
    assert _emails(banco) == []


def test_conta_nao_confirmada_tambem_recebe_link(banco):
    _usuario(banco, confirmado=False)
    _pedir(banco)
    assert len(_emails(banco)) == 1


def test_segundo_pedido_em_menos_de_um_minuto_nao_envia(banco, ana):
    _pedir(banco)
    _pedir(banco, agora=T0 + timedelta(seconds=59))
    assert len(_emails(banco)) == 1
    _pedir(banco, agora=T0 + timedelta(seconds=60))
    primeiro, segundo = _emails(banco)
    # O link antigo foi trocado pelo novo: não vale mais.
    assert _redefinir(_texto_do_link(primeiro), agora=T0 + timedelta(seconds=61))[0] is R.INVALIDO
    assert _redefinir(_texto_do_link(segundo), agora=T0 + timedelta(seconds=61))[0] is R.OK


# --- Redefinir ---

def test_redefinir_troca_a_senha_encerra_sessoes_e_gasta_o_link(banco, ana):
    """Teste obrigatório 3."""
    _pedir(banco)
    texto = _texto_do_link(_emails(banco)[0])
    versao_antes = ana.sessao_versao

    assert _redefinir(texto) == (R.OK, {})
    banco.session.commit()

    assert ana.sessao_versao == versao_antes + 1          # sessões antigas caem
    assert autenticar(ana.email, SENHA, IP)[0] is ResultadoLogin.CREDENCIAIS_INVALIDAS
    assert autenticar(ana.email, NOVA, IP)[0] is ResultadoLogin.OK
    assert _redefinir(texto, senha="OutraSenha789")[0] is R.INVALIDO   # uso único


@pytest.mark.parametrize("minutos, esperado", [(59, R.OK), (60, R.EXPIRADO), (61, R.EXPIRADO)])
def test_link_vale_por_uma_hora(banco, ana, minutos, esperado):
    """Teste obrigatório 2: com 1 h ou mais, o link é recusado."""
    _pedir(banco)
    texto = _texto_do_link(_emails(banco)[0])
    assert _redefinir(texto, agora=T0 + timedelta(minutes=minutos))[0] is esperado
    banco.session.commit()
    senha_continua = esperado is R.EXPIRADO
    assert ana.verificar_senha(SENHA) is senha_continua


@pytest.mark.parametrize("senha, confirmacao, campo", [
    ("curta1", "curta1", "senha"),
    ("semnumero", "semnumero", "senha"),
    ("ana", "ana", "senha"),
    (NOVA, "Diferente456", "confirmacao"),
    ("", "", "senha"),
])
def test_senha_nova_recusada_nao_muda_nada_e_o_link_continua(banco, ana, senha, confirmacao, campo):
    _pedir(banco)
    texto = _texto_do_link(_emails(banco)[0])
    versao_antes = ana.sessao_versao

    resultado, erros = _redefinir(texto, senha=senha, confirmacao=confirmacao)
    banco.session.commit()

    assert resultado is R.SENHA_INVALIDA and campo in erros
    assert ana.verificar_senha(SENHA) and ana.sessao_versao == versao_antes
    assert _redefinir(texto)[0] is R.OK


def test_senha_igual_ao_prefixo_do_email_e_recusada(banco):
    _usuario(banco, email="joao2024@ifpb.edu.br")
    _pedir(banco, email="joao2024@ifpb.edu.br")
    texto = _texto_do_link(_emails(banco)[0])
    resultado, erros = _redefinir(texto, senha="JOAO2024")
    assert resultado is R.SENHA_INVALIDA and "senha" in erros


def test_link_desconhecido_e_link_de_confirmacao_nao_servem(banco, ana):
    assert _redefinir("inventado")[0] is R.INVALIDO
    assert _redefinir(None)[0] is R.INVALIDO
    texto_confirmacao = criar_token(ana, TipoToken.CONFIRMACAO, agora=T0)
    banco.session.commit()
    assert _redefinir(texto_confirmacao)[0] is R.INVALIDO
    assert ana.verificar_senha(SENHA)


def test_conta_desativada_depois_do_pedido_nao_redefine(banco, ana):
    _pedir(banco)
    texto = _texto_do_link(_emails(banco)[0])
    ana.ativo = False
    banco.session.commit()
    assert _redefinir(texto)[0] is R.INVALIDO
    assert ana.verificar_senha(SENHA)


def test_conta_nao_confirmada_fica_confirmada_e_pedido_em_espera_e_apagado(banco):
    """Teste obrigatório 4 (ALT-003): o impostor cadastrou o e-mail do Caio e pediu Admin."""
    caio = _usuario(banco, email="caio@ifpb.edu.br", confirmado=False)
    banco.session.add(SolicitacaoAdmin(
        usuario=caio, estado=EstadoSolicitacaoAdmin.AGUARDANDO_CONFIRMACAO))
    banco.session.commit()

    _pedir(banco, email="caio@ifpb.edu.br")
    texto = _texto_do_link(_emails(banco)[0])
    assert _redefinir(texto)[0] is R.OK
    banco.session.commit()

    assert caio.confirmado
    assert banco.session.execute(banco.select(SolicitacaoAdmin)).scalars().all() == []
    assert autenticar(caio.email, NOVA, IP)[0] is ResultadoLogin.OK


def test_conta_ja_confirmada_mantem_pedido_pendente(banco, ana):
    pedido = SolicitacaoAdmin(usuario=ana, estado=EstadoSolicitacaoAdmin.PENDENTE)
    banco.session.add(pedido)
    banco.session.commit()
    _pedir(banco)
    assert _redefinir(_texto_do_link(_emails(banco)[0]))[0] is R.OK
    banco.session.commit()
    assert pedido.estado is EstadoSolicitacaoAdmin.PENDENTE


# --- "Enviar outro" na página de link vencido ---

def test_link_vencido_pede_outro_sem_digitar_email(banco, ana):
    _pedir(banco)
    vencido = _texto_do_link(_emails(banco)[0])
    depois = T0 + timedelta(hours=2)

    assert reenviar_por_link_expirado(vencido, agora=depois)
    banco.session.commit()
    assert len(_emails(banco)) == 2
    novo = _texto_do_link(_emails(banco)[1])
    assert _redefinir(novo, agora=depois)[0] is R.OK


def test_enviar_outro_so_funciona_com_link_vencido(banco, ana):
    _pedir(banco)
    valido = _texto_do_link(_emails(banco)[0])
    assert not reenviar_por_link_expirado(valido, agora=T0 + timedelta(minutes=5))
    assert not reenviar_por_link_expirado("inventado", agora=T0)
    banco.session.commit()
    assert len(_emails(banco)) == 1


# --- Aviso de tentativa de cadastro (RF-001, decisão da #9) ---

def test_aviso_de_tentativa_de_cadastro_traz_link_de_recuperacao(banco, ana):
    cadastrar("Outra Pessoa", "ana", "ifpb.edu.br", "Qualquer123", "Qualquer123")
    banco.session.commit()
    (aviso,) = _emails(banco)
    assert "tentativa de cadastro" in aviso.assunto
    assert _redefinir(_texto_do_link(aviso))[0] is R.OK


def test_aviso_repetido_em_menos_de_um_minuto_nao_envia(banco, ana):
    pedir_recuperacao(ana.email)
    banco.session.commit()
    cadastrar("Outra Pessoa", "ana", "ifpb.edu.br", "Qualquer123", "Qualquer123")
    banco.session.commit()
    assert len(_emails(banco)) == 1
