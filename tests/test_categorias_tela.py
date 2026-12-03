"""Testes da Issue #13 (P-013), Etapa 2: telas de categorias do Administrador."""
import re

import pytest

from app.domain.exclusao import INCLUIR_EXCLUIDOS
from app.models import Categoria, LogEvento, Perfil, TipoCategoria, Usuario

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


def _categorias(banco, excluidas=False):
    banco.session.expire_all()
    consulta = banco.select(Categoria).order_by(Categoria.id)
    if excluidas:
        consulta = consulta.execution_options(**{INCLUIR_EXCLUIDOS: True})
    return banco.session.execute(consulta).scalars().all()


@pytest.fixture
def adm(app, banco):
    _pessoa(banco, "adm@ifpb.edu.br", Perfil.ADMINISTRADOR)
    return _entrar(app, "adm@ifpb.edu.br")


@pytest.fixture
def computador(banco):
    categoria = Categoria(nome="Computador", tipo=TipoCategoria.EQUIPAMENTO, icone="pc-display")
    banco.session.add(categoria)
    banco.session.commit()
    return categoria


def _nova(cliente, nome="Webcam", tipo="PERIFERICO", icone="webcam"):
    return _postar(cliente, "/admin/categorias/nova",
                   {"nome": nome, "tipo": tipo, "icone": icone})


# --- Lista e criação ----------------------------------------------------------------

def test_lista_mostra_icone_nome_tipo_e_link_no_cabecalho(adm, computador):
    html = _texto(_req(adm, "get", "/admin/categorias"))
    assert "bi-pc-display" in html and "Computador" in html and "Equipamento" in html
    assert 'href="/admin/categorias"' in html


def test_criar_pela_tela(adm, banco):
    resposta = _nova(adm)
    assert resposta.status_code == 302
    (categoria,) = _categorias(banco)
    assert (categoria.nome, categoria.tipo, categoria.icone) == ("Webcam", TipoCategoria.PERIFERICO, "webcam")
    assert 'Categoria “Webcam” criada.' in _texto(_req(adm, "get", "/admin/categorias"))


def test_nome_repetido_mostra_erro_e_nao_cria(adm, banco, computador):
    resposta = _nova(adm, nome=" computador ", tipo="EQUIPAMENTO", icone="pc")
    assert resposta.status_code == 400
    assert "Já existe uma categoria com este nome." in _texto(resposta)
    assert len(_categorias(banco)) == 1


def test_sem_tipo_e_sem_icone_mostra_os_erros(adm, banco):
    resposta = _postar(adm, "/admin/categorias/nova", {"nome": "Lousa"})
    html = _texto(resposta)
    assert resposta.status_code == 400
    assert "Escolha Equipamento ou Periférico." in html and "Escolha um ícone da lista." in html
    assert _categorias(banco) == []


# --- Edição -------------------------------------------------------------------------

def test_editar_troca_nome_e_icone_e_ignora_tipo_enviado(adm, banco, computador):
    url = f"/admin/categorias/{computador.id}/editar"
    assert "o tipo não muda depois de criada" in _texto(_req(adm, "get", url))

    resposta = _postar(adm, url, {"nome": "Desktop", "icone": "pc", "tipo": "PERIFERICO"})

    assert resposta.status_code == 302
    (categoria,) = _categorias(banco)
    assert (categoria.nome, categoria.icone, categoria.tipo) == ("Desktop", "pc", TipoCategoria.EQUIPAMENTO)


# --- Exclusão com confirmação (RF-011, ALT-004) ----------------------------------------

def test_abrir_a_confirmacao_e_desistir_nao_exclui(adm, banco, computador):
    html = _texto(_req(adm, "get", f"/admin/categorias/{computador.id}/excluir"))
    assert "Excluir categoria?" in html and "Computador" in html and "Desistir" in html
    assert len(_categorias(banco)) == 1      # só abrir não muda nada


def test_confirmar_exclui_logicamente_e_libera_o_nome(adm, banco, computador):
    url = f"/admin/categorias/{computador.id}/excluir"
    assert _postar(adm, url, {}).status_code == 302

    assert _categorias(banco) == []
    (guardada,) = _categorias(banco, excluidas=True)
    assert guardada.excluido
    assert banco.session.execute(
        banco.select(LogEvento).filter_by(entidade="Categoria", acao="EXCLUIR")).scalar_one()
    assert "Nenhuma categoria cadastrada." in _texto(_req(adm, "get", "/admin/categorias"))

    assert _nova(adm, nome="Computador", tipo="EQUIPAMENTO", icone="pc-display").status_code == 302
    assert _req(adm, "get", url).status_code == 404   # a excluída não abre mais


# --- Permissões ---------------------------------------------------------------------

@pytest.mark.parametrize("email, perfil", [
    ("bia@academico.ifpb.edu.br", Perfil.ESTUDANTE),
    ("joao@ifpb.edu.br", Perfil.SERVIDOR),
])
def test_quem_nao_e_admin_recebe_403_e_nao_ve_o_link(app, banco, computador, email, perfil):
    _pessoa(banco, email, perfil)
    cliente = _entrar(app, email)

    assert 'href="/admin/categorias"' not in _texto(_req(cliente, "get", "/minha-conta"))
    assert _req(cliente, "get", "/admin/categorias").status_code == 403
    # Mesmo mandando o POST direto (com um token CSRF válido), nada muda.
    csrf = _csrf(_texto(_req(cliente, "get", "/minha-conta")))
    for url, dados in [
        ("/admin/categorias/nova", {"nome": "X", "tipo": "EQUIPAMENTO", "icone": "pc"}),
        (f"/admin/categorias/{computador.id}/editar", {"nome": "X", "icone": "pc"}),
        (f"/admin/categorias/{computador.id}/excluir", {}),
    ]:
        assert _req(cliente, "post", url, data={**dados, "csrf_token": csrf}).status_code == 403
    (categoria,) = _categorias(banco)
    assert categoria.nome == "Computador" and not categoria.excluido


def test_sem_login_vai_para_o_entrar(app, banco):
    resposta = _req(app.test_client(), "get", "/admin/categorias")
    assert resposta.status_code == 302 and "/entrar" in resposta.headers["Location"]
