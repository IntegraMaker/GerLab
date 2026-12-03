"""Testes da Issue #12 (P-012), Etapa 2: telas de "Minha conta"."""
import re

import pytest

from app.models import EstadoSolicitacaoAdmin, Notificacao, Perfil, SolicitacaoAdmin, Usuario

SENHA, NOVA = "Segredo123", "Novinha456"


def _pessoa(banco, email, perfil=Perfil.SERVIDOR):
    usuario = Usuario(nome="Pessoa " + email.split("@")[0], email=email, perfil=perfil,
                      ativo=True, confirmado=True)
    usuario.definir_senha(SENHA)
    banco.session.add(usuario)
    banco.session.commit()
    return usuario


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


def _entrar(app, email, senha=SENHA):
    """Um "aparelho" novo (cliente próprio) já logado."""
    cliente = app.test_client()
    resposta = _postar(cliente, "/entrar", {"email": email, "senha": senha})
    assert resposta.status_code == 302 and "/entrar" not in resposta.headers["Location"]
    return cliente


def _trocar(cliente, atual=SENHA, nova=NOVA, confirmacao=None):
    return _postar(cliente, "/minha-conta/senha", {
        "senha_atual": atual, "senha": nova,
        "confirmacao": nova if confirmacao is None else confirmacao,
    }, pagina="/minha-conta")


def _logado(cliente):
    """True se a sessão ainda vale (a página protegida abre)."""
    return _req(cliente, "get", "/minha-conta").status_code == 200


def _recarregar(banco, usuario):
    banco.session.expire_all()
    return banco.session.get(Usuario, usuario.id)


@pytest.fixture
def ana(banco):
    return _pessoa(banco, "ana@ifpb.edu.br")


# --- Página ----------------------------------------------------------------------

def test_sem_login_vai_para_o_entrar(app, banco):
    resposta = _req(app.test_client(), "get", "/minha-conta")
    assert resposta.status_code == 302 and "/entrar" in resposta.headers["Location"]


def test_pagina_mostra_os_dados_e_o_cabecalho_tem_o_link(app, ana):
    html = _texto(_req(_entrar(app, ana.email), "get", "/minha-conta"))
    assert "Pessoa ana" in html and "ana@ifpb.edu.br" in html and "Servidor" in html
    assert 'href="/minha-conta"' in html
    assert "Solicitar perfil de Administrador" in html


# --- Alterar a senha (RF-027) ----------------------------------------------------

def test_senha_atual_errada_nada_muda_e_nao_derruba_ninguem(app, banco, ana):
    aqui, celular = _entrar(app, ana.email), _entrar(app, ana.email)

    resposta = _trocar(aqui, atual="Errada999")

    assert resposta.status_code == 400
    assert "A senha atual está incorreta." in _texto(resposta)
    assert NOVA not in _texto(resposta)          # a senha nunca volta para a página
    assert _recarregar(banco, ana).verificar_senha(SENHA)
    assert _logado(aqui) and _logado(celular)


def test_troca_valida_mantem_esta_sessao_e_derruba_as_outras(app, banco, ana):
    aqui, celular = _entrar(app, ana.email), _entrar(app, ana.email)

    resposta = _trocar(aqui)

    assert resposta.status_code == 302 and resposta.headers["Location"].endswith("/minha-conta")
    assert "Senha alterada!" in _texto(_req(aqui, "get", "/minha-conta"))
    assert _logado(aqui)
    assert not _logado(celular)
    assert _recarregar(banco, ana).verificar_senha(NOVA)
    _entrar(app, ana.email, NOVA)                # a senha nova abre a conta


def test_nova_senha_fora_da_politica_mostra_o_erro(app, banco, ana):
    resposta = _trocar(_entrar(app, ana.email), nova=NOVA, confirmacao="Diferente789")
    assert resposta.status_code == 400
    assert "As duas senhas precisam ser iguais." in _texto(resposta)
    assert _recarregar(banco, ana).verificar_senha(SENHA)


def test_estudante_tambem_troca_a_propria_senha(app, banco):
    bia = _pessoa(banco, "bia@academico.ifpb.edu.br", Perfil.ESTUDANTE)
    assert _trocar(_entrar(app, bia.email)).status_code == 302
    assert _recarregar(banco, bia).verificar_senha(NOVA)


# --- Pedido de Administrador (RF-003) --------------------------------------------

def _pedidos(banco):
    banco.session.expire_all()
    return banco.session.execute(banco.select(SolicitacaoAdmin)).scalars().all()


def _pedir(cliente):
    return _postar(cliente, "/minha-conta/solicitar-admin", {}, pagina="/minha-conta")


def test_servidor_pede_fica_pendente_e_admins_avisados(app, banco, ana):
    adm = _pessoa(banco, "adm@ifpb.edu.br", Perfil.ADMINISTRADOR)
    cliente = _entrar(app, ana.email)

    resposta = _pedir(cliente)

    assert resposta.status_code == 302
    (pedido,) = _pedidos(banco)
    assert pedido.estado is EstadoSolicitacaoAdmin.PENDENTE
    assert banco.session.execute(
        banco.select(Notificacao).filter_by(destinatario_id=adm.id)).scalar_one()
    html = _texto(_req(cliente, "get", "/minha-conta"))
    assert "Pedido enviado!" in html and "Pedido em análise" in html
    assert "Solicitar perfil de Administrador</button>" not in html


def test_segundo_pedido_da_409(app, banco, ana):
    cliente = _entrar(app, ana.email)
    _pedir(cliente)
    # A página já não mostra o botão: o token CSRF vem da própria página.
    resposta = _pedir(cliente)
    assert resposta.status_code == 409
    assert len(_pedidos(banco)) == 1


@pytest.mark.parametrize("email, perfil", [
    ("bia@academico.ifpb.edu.br", Perfil.ESTUDANTE),
    ("adm@ifpb.edu.br", Perfil.ADMINISTRADOR),
])
def test_quem_nao_e_servidor_nao_ve_o_botao_e_recebe_403(app, banco, email, perfil):
    _pessoa(banco, email, perfil)
    cliente = _entrar(app, email)

    assert "Solicitar perfil de Administrador" not in _texto(_req(cliente, "get", "/minha-conta"))
    assert _pedir(cliente).status_code == 403
    assert _pedidos(banco) == []


def test_depois_de_recusado_mostra_o_motivo_e_deixa_pedir_de_novo(app, banco, ana):
    banco.session.add(SolicitacaoAdmin(usuario=ana, estado=EstadoSolicitacaoAdmin.RECUSADA,
                                       justificativa="Faltou o memorando."))
    banco.session.commit()
    cliente = _entrar(app, ana.email)

    html = _texto(_req(cliente, "get", "/minha-conta"))
    assert "Seu último pedido foi recusado." in html and "Faltou o memorando." in html

    assert _pedir(cliente).status_code == 302
    assert len(_pedidos(banco)) == 2
