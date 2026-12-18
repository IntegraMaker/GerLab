"""Testes da Issue #16 (P-016), Etapa 2: telas de periférico do Administrador
(SPEC-03 RF-007, UC14 FA1)."""
import re
from decimal import Decimal

import pytest

from app.models import Categoria, Equipamento, Perfil, Periferico, Sala, TipoCategoria, Usuario

SENHA = "Segredo123"


def _pessoa(banco, email, perfil):
    usuario = Usuario(nome="Pessoa", email=email, perfil=perfil, ativo=True, confirmado=True)
    usuario.definir_senha(SENHA)
    banco.session.add(usuario)
    banco.session.commit()
    return usuario


def _req(cliente, metodo, url, **kwargs):
    with cliente.application.app_context():
        return getattr(cliente, metodo)(url, **kwargs)


def _csrf(html):
    return re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html).group(1)


def _postar(cliente, url, dados):
    csrf = _csrf(_req(cliente, "get", url).get_data(as_text=True))
    return _req(cliente, "post", url, data={**dados, "csrf_token": csrf})


def _texto(resposta):
    return resposta.get_data(as_text=True)


def _entrar(app, banco, email, perfil):
    usuario = _pessoa(banco, email, perfil)
    cliente = app.test_client()
    resposta = _postar(cliente, "/entrar", {"email": email, "senha": SENHA})
    assert resposta.status_code == 302
    return cliente, usuario


def _perifericos(banco):
    banco.session.expire_all()
    return banco.session.execute(banco.select(Periferico).order_by(Periferico.id)).scalars().all()


@pytest.fixture
def cenario(banco):
    sala = Sala(nome="Lab 1", bloco="Bloco C", largura_m=Decimal("12"), comprimento_m=Decimal("8"))
    computador = Categoria(nome="Computador", tipo=TipoCategoria.EQUIPAMENTO, icone="pc-display")
    mouse = Categoria(nome="Mouse", tipo=TipoCategoria.PERIFERICO, icone="mouse")
    banco.session.add_all([sala, computador, mouse])
    banco.session.flush()
    pc = Equipamento(sala_id=sala.id, categoria_id=computador.id, nome="PC-01",
                     pos_x=Decimal("0.25"), pos_y=Decimal("0.25"))
    banco.session.add(pc)
    banco.session.commit()
    return {"sala": sala.id, "pc": pc.id, "computador": computador.id, "mouse": mouse.id}


@pytest.fixture
def adm(app, banco):
    return _entrar(app, banco, "adm@ifpb.edu.br", Perfil.ADMINISTRADOR)


def _novo(cliente, cenario, **campos):
    dados = {"nome": "Mouse USB", "categoria": str(cenario["mouse"])}
    dados.update(campos)
    return _postar(cliente, f"/admin/equipamentos/{cenario['pc']}/perifericos/novo", dados)


# --- Acesso ---------------------------------------------------------------------------------

@pytest.mark.parametrize("perfil", [Perfil.ESTUDANTE, Perfil.SERVIDOR])
def test_so_administrador_abre_o_formulario_de_periferico(app, banco, cenario, perfil):
    cliente, _ = _entrar(app, banco, "outro@ifpb.edu.br", perfil)
    url = f"/admin/equipamentos/{cenario['pc']}/perifericos/novo"
    assert _req(cliente, "get", url).status_code == 403


def test_formulario_so_oferece_categorias_de_periferico(adm, cenario):
    cliente, _ = adm
    html = _texto(_req(cliente, "get", f"/admin/equipamentos/{cenario['pc']}/perifericos/novo"))
    assert "Mouse" in html and "Computador" not in html
    assert "PC-01" in html   # mostra a qual equipamento será ligado


# --- Criar e listar sob o equipamento -------------------------------------------------------

def test_criar_aparece_sob_o_equipamento_na_pagina_da_sala(adm, banco, cenario):
    cliente, _ = adm
    resposta = _novo(cliente, cenario)

    assert resposta.status_code == 302
    assert resposta.headers["Location"].endswith(f"/admin/salas/{cenario['sala']}")
    (periferico,) = _perifericos(banco)
    assert periferico.equipamento_id == cenario["pc"]
    html = _texto(_req(cliente, "get", f"/admin/salas/{cenario['sala']}"))
    assert 'aria-label="Periféricos de PC-01"' in html and "Mouse USB" in html
    assert "1 de 200 equipamentos" in html   # periférico não conta no limite de equipamentos


def test_categoria_de_equipamento_ou_nome_vazio_volta_com_erro(adm, banco, cenario):
    cliente, _ = adm
    resposta = _novo(cliente, cenario, nome="  ", categoria=str(cenario["computador"]))

    assert resposta.status_code == 400
    html = _texto(resposta)
    assert "Informe o nome." in html and "Escolha uma categoria de periférico." in html
    assert _perifericos(banco) == []


# --- Editar ---------------------------------------------------------------------------------

def test_editar_mostra_dados_atuais_e_salva(adm, banco, cenario):
    cliente, _ = adm
    _novo(cliente, cenario)
    (periferico,) = _perifericos(banco)
    url = f"/admin/perifericos/{periferico.id}/editar"

    assert 'value="Mouse USB"' in _texto(_req(cliente, "get", url))
    resposta = _postar(cliente, url, {"nome": "Mouse sem fio", "categoria": str(cenario["mouse"])})

    assert resposta.status_code == 302
    assert _perifericos(banco)[0].nome == "Mouse sem fio"


# --- Equipamento ou periférico inexistentes/excluídos → 404 ----------------------------------

def test_equipamento_excluido_ou_inexistente_da_404(adm, banco, cenario):
    cliente, usuario = adm
    _novo(cliente, cenario)
    (periferico,) = _perifericos(banco)
    assert _req(cliente, "get", "/admin/equipamentos/99999/perifericos/novo").status_code == 404
    assert _req(cliente, "get", "/admin/perifericos/99999/editar").status_code == 404

    banco.session.get(Equipamento, cenario["pc"]).excluir(usuario)
    banco.session.commit()

    assert _req(cliente, "get", f"/admin/equipamentos/{cenario['pc']}/perifericos/novo").status_code == 404
    assert _req(cliente, "get", f"/admin/perifericos/{periferico.id}/editar").status_code == 404
