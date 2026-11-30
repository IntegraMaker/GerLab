"""Testes da Issue #9 (P-009), Etapa 2: tela e rota de cadastro."""
import re

import pytest

from app.models import EmailPendente, Perfil, SolicitacaoAdmin, Usuario

SENHA = "Segredo123"


@pytest.fixture
def cliente(app, banco):
    return app.test_client()


def _token_csrf(cliente):
    html = cliente.get("/cadastro").get_data(as_text=True)
    return re.search(r'name="csrf_token" type="hidden" value="([^"]+)"', html).group(1)


def _enviar(cliente, **mudancas):
    dados = {"nome": "João Lima", "prefixo": "joao.lima", "dominio": "ifpb.edu.br",
             "senha": SENHA, "confirmacao": SENHA}
    dados.update(mudancas)
    dados["csrf_token"] = _token_csrf(cliente)
    return cliente.post("/cadastro", data=dados)


def _todos(banco, modelo):
    return banco.session.execute(banco.select(modelo)).scalars().all()


def _existente(banco, confirmado=True):
    usuario = Usuario(nome="Dona da Conta", email="joao.lima@ifpb.edu.br",
                      perfil=Perfil.SERVIDOR, ativo=True, confirmado=confirmado)
    usuario.definir_senha("OutraSenha9")
    banco.session.add(usuario)
    banco.session.commit()
    return usuario


def test_pagina_mostra_o_formulario(cliente):
    resposta = cliente.get("/cadastro")
    html = resposta.get_data(as_text=True)
    assert resposta.status_code == 200
    for campo in ("nome", "prefixo", "dominio", "senha", "confirmacao", "solicitar_admin"):
        assert f'name="{campo}"' in html
    assert 'name="perfil"' not in html


@pytest.mark.parametrize("dominio, perfil", [
    ("academico.ifpb.edu.br", Perfil.ESTUDANTE),
    ("ifpb.edu.br", Perfil.SERVIDOR),
])
def test_dominio_define_o_perfil_e_campo_forjado_e_ignorado(cliente, banco, dominio, perfil):
    resposta = _enviar(cliente, dominio=dominio, perfil="ADMINISTRADOR", confirmado="1")

    assert resposta.status_code == 302
    assert resposta.headers["Location"] == "/entrar"
    (usuario,) = _todos(banco, Usuario)
    assert usuario.perfil is perfil
    assert usuario.confirmado is False
    assert len(_todos(banco, EmailPendente)) == 1


def test_prefixo_com_arroba_da_400(cliente, banco):
    resposta = _enviar(cliente, prefixo="joao@ifpb.edu.br")
    assert resposta.status_code == 400
    assert "Informe só a parte antes do @." in resposta.get_data(as_text=True)
    assert _todos(banco, Usuario) == []


@pytest.mark.parametrize("mudanca, mensagem", [
    ({"senha": "abc", "confirmacao": "abc"}, "pelo menos 8 caracteres"),
    ({"confirmacao": "Outra12345"}, "As duas senhas precisam ser iguais."),
])
def test_senha_recusada_mantem_os_outros_campos(cliente, banco, mudanca, mensagem):
    resposta = _enviar(cliente, dominio="academico.ifpb.edu.br", **mudanca)
    html = resposta.get_data(as_text=True)

    assert resposta.status_code == 400
    assert mensagem in html
    assert 'value="João Lima"' in html
    assert 'value="joao.lima"' in html
    assert re.search(r'<input checked[^>]*value="academico\.ifpb\.edu\.br"', html)
    # a senha digitada nunca volta para a página
    assert SENHA not in html and "Outra12345" not in html
    assert _todos(banco, Usuario) == []


@pytest.mark.parametrize("confirmado", [True, False])
def test_email_existente_tem_a_mesma_resposta_do_novo(cliente, banco, confirmado):
    nova = _enviar(cliente, prefixo="outra.pessoa")
    pagina_nova = cliente.get("/entrar").get_data(as_text=True)
    dono = _existente(banco, confirmado)

    repetida = _enviar(cliente)
    pagina_repetida = cliente.get("/entrar").get_data(as_text=True)

    def sem_token(html):
        return re.sub(r'(value|content)="[^"]{40,}"', "", html)

    assert (nova.status_code, nova.headers["Location"]) == (
        repetida.status_code, repetida.headers["Location"])
    assert "Cadastro recebido" in pagina_repetida
    assert sem_token(pagina_nova) == sem_token(pagina_repetida)
    assert len(_todos(banco, Usuario)) == 2   # a outra pessoa e o dono
    avisos = [e for e in _todos(banco, EmailPendente) if e.destinatario == dono.email]
    assert len(avisos) == 1
    assert ("tentativa" in avisos[0].assunto) is confirmado


def test_estudante_marcando_solicitar_admin_nao_cria_pedido(cliente, banco):
    resposta = _enviar(cliente, dominio="academico.ifpb.edu.br", solicitar_admin="y")
    assert resposta.status_code == 302
    assert len(_todos(banco, Usuario)) == 1
    assert _todos(banco, SolicitacaoAdmin) == []


def test_servidor_marcando_solicitar_admin_cria_pedido(cliente, banco):
    _enviar(cliente, solicitar_admin="y")
    assert len(_todos(banco, SolicitacaoAdmin)) == 1


@pytest.mark.parametrize("mudanca", [
    {"dominio": "gmail.com"}, {"dominio": ""}, {"nome": ""}, {"nome": "Jo\x00ao"},
])
def test_dados_invalidos_dao_400_e_nao_criam_conta(cliente, banco, mudanca):
    assert _enviar(cliente, **mudanca).status_code == 400
    assert _todos(banco, Usuario) == [] and _todos(banco, EmailPendente) == []


def test_sem_token_csrf_nao_cria_conta(cliente, banco):
    resposta = cliente.post("/cadastro", data={
        "nome": "João", "prefixo": "joao", "dominio": "ifpb.edu.br",
        "senha": SENHA, "confirmacao": SENHA})
    assert resposta.status_code == 400
    assert _todos(banco, Usuario) == []


def test_conta_nova_ainda_nao_consegue_entrar(cliente, banco):
    _enviar(cliente)
    resposta = cliente.post("/entrar", data={
        "email": "joao.lima@ifpb.edu.br", "senha": SENHA,
        "csrf_token": _token_csrf(cliente)})
    assert "ainda não foi confirmada" in resposta.get_data(as_text=True)


def test_quem_ja_entrou_vai_para_o_inicio(cliente, banco):
    _existente(banco)
    cliente.post("/entrar", data={"email": "joao.lima@ifpb.edu.br", "senha": "OutraSenha9",
                                  "csrf_token": _token_csrf(cliente)})
    resposta = cliente.get("/cadastro")
    assert resposta.status_code == 302 and resposta.headers["Location"] == "/"


def test_login_tem_link_para_criar_conta(cliente):
    html = cliente.get("/entrar").get_data(as_text=True)
    assert 'href="/cadastro"' in html
