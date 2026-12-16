"""Testes da Issue #14 (P-014), Etapa 2: telas de salas do Administrador."""
import re
from decimal import Decimal

import pytest

from app.domain.exclusao import INCLUIR_EXCLUIDOS
from app.models import LogEvento, Perfil, Sala, Usuario

SENHA = "Segredo123"


def _pessoa(banco, email, perfil):
    usuario = Usuario(nome="Pessoa", email=email, perfil=perfil, ativo=True, confirmado=True)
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
    csrf = _csrf(_req(cliente, "get", pagina or url).get_data(as_text=True))
    return _req(cliente, "post", url, data={**dados, "csrf_token": csrf})


def _texto(resposta):
    return resposta.get_data(as_text=True)


def _entrar(app, email):
    cliente = app.test_client()
    resposta = _postar(cliente, "/entrar", {"email": email, "senha": SENHA})
    assert resposta.status_code == 302
    return cliente


def _salas(banco, excluidas=False):
    banco.session.expire_all()
    consulta = banco.select(Sala).order_by(Sala.id)
    if excluidas:
        consulta = consulta.execution_options(**{INCLUIR_EXCLUIDOS: True})
    return banco.session.execute(consulta).scalars().all()


def _logs(banco, acao):
    return banco.session.execute(
        banco.select(LogEvento).filter_by(entidade="Sala", acao=acao)).scalars().all()


@pytest.fixture
def adm(app, banco):
    _pessoa(banco, "adm@ifpb.edu.br", Perfil.ADMINISTRADOR)
    return _entrar(app, "adm@ifpb.edu.br")


@pytest.fixture
def lab1(banco):
    sala = Sala(nome="Lab 1", bloco="Bloco C", largura_m=Decimal("12.5"),
                comprimento_m=Decimal("8"), observacoes="Ar-condicionado")
    banco.session.add(sala)
    banco.session.commit()
    return sala


def _nova(cliente, nome="Lab 2", bloco="Bloco C", largura="10", comprimento="7,5", observacoes=""):
    return _postar(cliente, "/admin/salas/nova", {
        "nome": nome, "bloco": bloco, "largura": largura,
        "comprimento": comprimento, "observacoes": observacoes})


# --- Lista e criação ----------------------------------------------------------------

def test_lista_mostra_dados_e_link_no_cabecalho(adm, lab1):
    html = _texto(_req(adm, "get", "/admin/salas"))
    assert "Lab 1" in html and "Bloco C" in html and "12,50 × 8,00 m" in html
    assert "Ar-condicionado" in html
    assert 'href="/admin/salas"' in html


def test_criar_pela_tela_com_virgula(adm, banco):
    resposta = _nova(adm)
    assert resposta.status_code == 302
    (sala,) = _salas(banco)
    assert (sala.nome, sala.largura_m, sala.comprimento_m) == ("Lab 2", Decimal("10"), Decimal("7.5"))
    assert "Sala “Lab 2” (Bloco C) criada." in _texto(_req(adm, "get", "/admin/salas"))


# Teste obrigatório 1, pela tela: a mensagem aparece e o texto digitado é mantido.
@pytest.mark.parametrize("invalida", ["0", "-1", "abc", "100,01"])
def test_dimensao_invalida_mostra_erro_e_nao_cria(adm, banco, invalida):
    resposta = _nova(adm, largura=invalida)
    html = _texto(resposta)
    assert resposta.status_code == 400
    assert "Informe um número maior que 0 e até 100" in html
    assert f'value="{invalida}"' in html and 'value="Lab 2"' in html
    assert _salas(banco) == []


# Teste obrigatório 2, pela tela.
def test_nome_repetido_no_bloco_recusado_e_em_outro_bloco_aceito(adm, banco, lab1):
    resposta = _nova(adm, nome=" lab 1 ", bloco="bloco c")
    assert resposta.status_code == 400
    assert "Já existe uma sala com este nome neste bloco." in _texto(resposta)

    assert _nova(adm, nome="Lab 1", bloco="Bloco D").status_code == 302
    assert [(s.bloco, s.nome) for s in _salas(banco)] == [("Bloco C", "Lab 1"), ("Bloco D", "Lab 1")]


# --- Edição -------------------------------------------------------------------------

def test_editar_mostra_valores_com_virgula_e_salva(adm, banco, lab1):
    url = f"/admin/salas/{lab1.id}/editar"
    html = _texto(_req(adm, "get", url))
    assert 'value="12,50"' in html and 'value="Lab 1"' in html

    resposta = _postar(adm, url, {"nome": "Lab 1", "bloco": "Bloco C", "largura": "15",
                                  "comprimento": "8", "observacoes": ""})

    assert resposta.status_code == 302
    (sala,) = _salas(banco)
    assert sala.largura_m == Decimal("15") and sala.observacoes == ""
    assert len(_logs(banco, "EDITAR")) == 1


# --- Teste obrigatório 3: exclusão exige confirmação e grava log; desistir não altera nada

def test_abrir_a_confirmacao_e_desistir_nao_altera_nada(adm, banco, lab1):
    html = _texto(_req(adm, "get", f"/admin/salas/{lab1.id}/excluir"))
    assert "Excluir sala?" in html and "Lab 1" in html
    assert 'href="/admin/salas">Desistir</a>' in html      # desistir = só voltar (GET)

    assert _req(adm, "get", "/admin/salas").status_code == 200   # clicou em Desistir
    (sala,) = _salas(banco)
    assert not sala.excluido and _logs(banco, "EXCLUIR") == []


def test_confirmar_exclui_logicamente_grava_log_e_libera_o_nome(adm, banco, lab1):
    url = f"/admin/salas/{lab1.id}/excluir"
    assert _postar(adm, url, {}).status_code == 302

    assert _salas(banco) == []
    (guardada,) = _salas(banco, excluidas=True)
    assert guardada.excluido
    (log,) = _logs(banco, "EXCLUIR")
    assert log.valor_anterior["nome"] == "Lab 1"
    assert "Nenhuma sala cadastrada." in _texto(_req(adm, "get", "/admin/salas"))

    assert _nova(adm, nome="Lab 1").status_code == 302      # nome livre no bloco
    assert _req(adm, "get", url).status_code == 404         # a excluída não abre mais


def test_excluir_sem_token_csrf_nao_exclui(adm, banco, lab1):
    resposta = _req(adm, "post", f"/admin/salas/{lab1.id}/excluir", data={})
    assert resposta.status_code == 400
    assert not _salas(banco)[0].excluido


# --- Permissões ---------------------------------------------------------------------

@pytest.mark.parametrize("email, perfil", [
    ("bia@academico.ifpb.edu.br", Perfil.ESTUDANTE),
    ("joao@ifpb.edu.br", Perfil.SERVIDOR),
])
def test_quem_nao_e_admin_recebe_403_e_nao_ve_o_link(app, banco, lab1, email, perfil):
    _pessoa(banco, email, perfil)
    cliente = _entrar(app, email)

    assert 'href="/admin/salas"' not in _texto(_req(cliente, "get", "/minha-conta"))
    assert _req(cliente, "get", "/admin/salas").status_code == 403
    csrf = _csrf(_texto(_req(cliente, "get", "/minha-conta")))
    dados = {"nome": "X", "bloco": "Y", "largura": "5", "comprimento": "5"}
    for url in ["/admin/salas/nova", f"/admin/salas/{lab1.id}/editar",
                f"/admin/salas/{lab1.id}/excluir"]:
        assert _req(cliente, "post", url, data={**dados, "csrf_token": csrf}).status_code == 403
    (sala,) = _salas(banco)
    assert sala.nome == "Lab 1" and not sala.excluido


def test_sem_login_vai_para_o_entrar(app, banco):
    resposta = _req(app.test_client(), "get", "/admin/salas")
    assert resposta.status_code == 302 and "/entrar" in resposta.headers["Location"]
