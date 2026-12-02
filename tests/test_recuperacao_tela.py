"""Testes da Issue #11 (P-011), Etapa 2: telas de recuperação de senha."""
import re
from datetime import datetime, timedelta, timezone

import pytest

from app.models import (
    EmailPendente, EstadoSolicitacaoAdmin, Perfil, SolicitacaoAdmin, TipoToken, Usuario,
)
from app.services.tokens import criar_token

EMAIL, SENHA, NOVA = "maria2024@ifpb.edu.br", "Segredo123", "Novinha456"
MSG_PEDIDO = "Se houver uma conta com este e-mail"


def _criar_usuario(banco, confirmado=True):
    usuario = Usuario(nome="Maria Teste", email=EMAIL, perfil=Perfil.SERVIDOR,
                      ativo=True, confirmado=confirmado)
    usuario.definir_senha(SENHA)
    banco.session.add(usuario)
    banco.session.commit()
    return usuario


@pytest.fixture
def maria(banco):
    return _criar_usuario(banco)


def _req(cliente, metodo, url, **kwargs):
    """Cada requisição num contexto novo, como no servidor de verdade
    (veja a explicação em tests/test_sessao.py)."""
    with cliente.application.app_context():
        return getattr(cliente, metodo)(url, **kwargs)


def _csrf(html):
    return re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html).group(1)


def _postar(cliente, url, dados, pagina=None):
    """Abre a página (para pegar o token CSRF) e envia o formulário."""
    csrf = _csrf(_req(cliente, "get", pagina or url).get_data(as_text=True))
    return _req(cliente, "post", url, data={**dados, "csrf_token": csrf})


def _texto(resposta):
    return resposta.get_data(as_text=True)


def _emails(banco):
    banco.session.expire_all()
    return banco.session.execute(
        banco.select(EmailPendente).order_by(EmailPendente.id)).scalars().all()


def _link(banco, usuario, horas_atras=0):
    agora = datetime.now(timezone.utc) - timedelta(hours=horas_atras)
    texto = criar_token(usuario, TipoToken.RECUPERACAO, agora=agora)
    banco.session.commit()
    return f"/recuperar/{texto}"


def _redefinir(cliente, url, senha=NOVA, confirmacao=None):
    return _postar(cliente, url, {
        "senha": senha, "confirmacao": senha if confirmacao is None else confirmacao})


def _entrar(cliente, senha):
    return _postar(cliente, "/entrar", {"email": EMAIL, "senha": senha})


def _logado(cliente):
    return _req(cliente, "get", "/").status_code == 200


# --- Esqueci minha senha ---

def test_login_tem_link_para_esqueci_minha_senha(app, banco):
    html = _texto(_req(app.test_client(), "get", "/entrar"))
    assert 'href="/esqueci-senha"' in html


def test_email_inexistente_e_existente_tem_a_mesma_resposta(app, banco, maria):
    """Teste obrigatório 1: a tela não revela quem tem conta."""
    cliente = app.test_client()
    respostas = []
    for email in ["ninguem@ifpb.edu.br", EMAIL]:
        resposta = _postar(cliente, "/esqueci-senha", {"email": email})
        assert resposta.status_code == 302 and resposta.headers["Location"] == "/entrar"
        respostas.append(_texto(_req(cliente, "get", "/entrar")))
    assert all(MSG_PEDIDO in html for html in respostas)
    (email,) = _emails(banco)   # só o e-mail que existe recebeu
    assert email.destinatario == EMAIL and "/recuperar/" in email.corpo


def test_pedido_sem_email_mostra_erro_e_nada_e_enviado(app, banco, maria):
    resposta = _postar(app.test_client(), "/esqueci-senha", {"email": ""})
    assert resposta.status_code == 400 and "Informe o e-mail." in _texto(resposta)
    assert _emails(banco) == []


def test_pedido_sem_csrf_e_recusado(app, banco, maria):
    resposta = _req(app.test_client(), "post", "/esqueci-senha", data={"email": EMAIL})
    assert resposta.status_code == 400
    assert _emails(banco) == []


# --- Página do link ---

def test_abrir_o_link_so_mostra_o_formulario(app, banco, maria):
    resposta = _req(app.test_client(), "get", _link(banco, maria))
    assert resposta.status_code == 200 and "Criar senha nova" in _texto(resposta)
    assert resposta.headers["Cache-Control"] == "no-store"
    assert resposta.headers["Referrer-Policy"] == "same-origin"
    banco.session.refresh(maria)
    assert maria.verificar_senha(SENHA)


def test_redefinir_derruba_sessoes_antigas_e_gasta_o_link(app, banco, maria):
    """Teste obrigatório 3 (e cenário 5 da SPEC-02): sessões antigas deixam de ser aceitas."""
    no_celular, no_computador = app.test_client(), app.test_client()
    _entrar(no_celular, SENHA)
    assert _logado(no_celular)

    url = _link(banco, maria)
    resposta = _redefinir(no_computador, url)
    assert resposta.status_code == 302 and resposta.headers["Location"] == "/entrar"
    assert "Senha alterada" in _texto(_req(no_computador, "get", "/entrar"))

    assert not _logado(no_celular)                          # a sessão antiga caiu
    de_novo = _req(no_computador, "get", url)
    assert de_novo.status_code == 400 and "Link inválido" in _texto(de_novo)

    _entrar(no_computador, SENHA)
    assert not _logado(no_computador)                       # senha antiga não entra
    _entrar(no_computador, NOVA)
    assert _logado(no_computador)


def test_quem_redefine_logado_tambem_sai(app, banco, maria):
    cliente = app.test_client()
    _entrar(cliente, SENHA)
    _redefinir(cliente, _link(banco, maria))
    assert not _logado(cliente)


def test_link_de_mais_de_uma_hora_e_recusado_e_oferece_enviar_outro(app, banco, maria):
    """Teste obrigatório 2."""
    url = _link(banco, maria, horas_atras=1)
    cliente = app.test_client()
    resposta = _req(cliente, "get", url)
    html = _texto(resposta)
    assert resposta.status_code == 400 and "Link vencido" in html and "Enviar outro" in html

    # Mesmo enviando a senha direto, nada muda.
    csrf = _csrf(_texto(_req(cliente, "get", "/esqueci-senha")))
    _req(cliente, "post", url, data={"senha": NOVA, "confirmacao": NOVA, "csrf_token": csrf})
    banco.session.refresh(maria)
    assert maria.verificar_senha(SENHA)


def test_enviar_outro_manda_link_novo_uma_vez_so(app, banco, maria):
    url = _link(banco, maria, horas_atras=2)
    cliente = app.test_client()
    csrf = _csrf(_texto(_req(cliente, "get", url)))

    resposta = _req(cliente, "post", f"{url}/reenviar", data={"csrf_token": csrf})
    assert resposta.status_code == 302 and resposta.headers["Location"] == "/entrar"
    (email,) = _emails(banco)
    assert "/recuperar/" in email.corpo

    # Segundo clique no mesmo link vencido: ele foi trocado pelo novo.
    de_novo = _req(cliente, "post", f"{url}/reenviar", data={"csrf_token": csrf})
    assert de_novo.status_code == 400 and "Link inválido" in _texto(de_novo)
    assert len(_emails(banco)) == 1


def test_enviar_outro_com_link_inventado_e_recusado(app, banco, maria):
    url = "/recuperar/inventado"
    resposta = _postar(app.test_client(), f"{url}/reenviar", {}, pagina="/esqueci-senha")
    assert resposta.status_code == 400 and "Link inválido" in _texto(resposta)
    assert _emails(banco) == []


@pytest.mark.parametrize("senha, confirmacao, mensagem", [
    ("curta1", "curta1", "pelo menos 8 caracteres"),
    (NOVA, "Diferente456", "As duas senhas precisam ser iguais."),
])
def test_senha_nova_recusada_mostra_o_motivo_e_o_link_continua(
        app, banco, maria, senha, confirmacao, mensagem):
    cliente = app.test_client()
    url = _link(banco, maria)
    resposta = _redefinir(cliente, url, senha, confirmacao)
    html = _texto(resposta)
    assert resposta.status_code == 400 and mensagem in html
    assert senha not in re.findall(r'value="([^"]*)"', html)   # a senha não volta para a página
    assert _redefinir(cliente, url).status_code == 302


def test_conta_nao_confirmada_fica_confirmada_e_entra(app, banco):
    """Teste obrigatório 4 (ALT-003)."""
    maria = _criar_usuario(banco, confirmado=False)
    banco.session.add(SolicitacaoAdmin(
        usuario=maria, estado=EstadoSolicitacaoAdmin.AGUARDANDO_CONFIRMACAO))
    banco.session.commit()

    cliente = app.test_client()
    assert _redefinir(cliente, _link(banco, maria)).status_code == 302
    _entrar(cliente, NOVA)
    assert _logado(cliente)
    banco.session.expire_all()
    assert banco.session.execute(banco.select(SolicitacaoAdmin)).scalars().all() == []
