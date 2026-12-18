"""Testes da Issue #16 (P-016), Etapa 3: telas de confirmação de exclusão (RF-011),
categoria em uso (ALT-004) e redução de sala (ALT-005)."""
import re
from decimal import Decimal

import pytest

from app.models import Categoria, Equipamento, Perfil, Periferico, Sala, TipoCategoria, Usuario

SENHA = "Segredo123"


def _req(cliente, metodo, url, **kwargs):
    with cliente.application.app_context():
        return getattr(cliente, metodo)(url, **kwargs)


def _csrf(html):
    return re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html).group(1)


def _postar(cliente, url, dados=None):
    csrf = _csrf(_req(cliente, "get", url).get_data(as_text=True))
    return _req(cliente, "post", url, data={**(dados or {}), "csrf_token": csrf})


def _texto(resposta):
    return resposta.get_data(as_text=True)


def _entrar(app, banco, email, perfil):
    usuario = Usuario(nome="Pessoa", email=email, perfil=perfil, ativo=True, confirmado=True)
    usuario.definir_senha(SENHA)
    banco.session.add(usuario)
    banco.session.commit()
    cliente = app.test_client()
    assert _postar(cliente, "/entrar", {"email": email, "senha": SENHA}).status_code == 302
    return cliente


def _excluido(banco, modelo, id_):
    banco.session.expire_all()
    item = banco.session.execute(banco.select(modelo).where(modelo.id == id_)
                                 .execution_options(incluir_excluidos=True)).scalar_one()
    return item.excluido


@pytest.fixture
def c(banco):
    sala = Sala(nome="Lab 1", bloco="Bloco C", largura_m=Decimal("12"), comprimento_m=Decimal("8"))
    computador = Categoria(nome="Computador", tipo=TipoCategoria.EQUIPAMENTO, icone="pc-display")
    mouse = Categoria(nome="Mouse", tipo=TipoCategoria.PERIFERICO, icone="mouse")
    banco.session.add_all([sala, computador, mouse])
    banco.session.flush()
    pc = Equipamento(sala_id=sala.id, categoria_id=computador.id, nome="PC-01",
                     pos_x=Decimal("10"), pos_y=Decimal("6"))
    banco.session.add(pc)
    banco.session.flush()
    mouse_usb = Periferico(equipamento_id=pc.id, categoria_id=mouse.id, nome="Mouse USB")
    banco.session.add(mouse_usb)
    banco.session.commit()
    return {"sala": sala.id, "pc": pc.id, "mouse_usb": mouse_usb.id,
            "computador": computador.id, "mouse": mouse.id}


@pytest.fixture
def adm(app, banco):
    return _entrar(app, banco, "adm@ifpb.edu.br", Perfil.ADMINISTRADOR)


# --- Excluir sala: confirmação lista o que sai junto -----------------------------------------

def test_confirmacao_da_sala_lista_equipamentos_e_perifericos_e_get_nao_exclui(adm, banco, c):
    html = _texto(_req(adm, "get", f"/admin/salas/{c['sala']}/excluir"))

    assert "Também serão excluídos 1 equipamento(s)" in html
    assert "PC-01" in html and "Mouse USB" in html
    assert not _excluido(banco, Sala, c["sala"]) and not _excluido(banco, Equipamento, c["pc"])


def test_confirmar_exclusao_da_sala_exclui_tudo(adm, banco, c):
    resposta = _postar(adm, f"/admin/salas/{c['sala']}/excluir")

    assert resposta.status_code == 302
    assert _excluido(banco, Sala, c["sala"]) and _excluido(banco, Equipamento, c["pc"])
    assert _excluido(banco, Periferico, c["mouse_usb"])


# --- Excluir equipamento e periférico ----------------------------------------------------------

def test_excluir_equipamento_confirma_listando_perifericos_e_exclui(adm, banco, c):
    url = f"/admin/equipamentos/{c['pc']}/excluir"
    html = _texto(_req(adm, "get", url))
    assert "Também serão excluídos 1 periférico(s)" in html and "Mouse USB" in html
    assert f'href="/admin/salas/{c["sala"]}"' in html   # Desistir volta para a sala

    resposta = _postar(adm, url)

    assert resposta.status_code == 302 and resposta.headers["Location"].endswith(f"/admin/salas/{c['sala']}")
    assert _excluido(banco, Equipamento, c["pc"]) and _excluido(banco, Periferico, c["mouse_usb"])
    assert "Nenhum equipamento nesta sala." in _texto(_req(adm, "get", f"/admin/salas/{c['sala']}"))


def test_excluir_periferico_mantem_o_equipamento(adm, banco, c):
    resposta = _postar(adm, f"/admin/perifericos/{c['mouse_usb']}/excluir")

    assert resposta.status_code == 302
    assert _excluido(banco, Periferico, c["mouse_usb"]) and not _excluido(banco, Equipamento, c["pc"])


def test_exclusao_sem_csrf_ou_por_quem_nao_e_admin_nao_exclui(app, adm, banco, c):
    assert _req(adm, "post", f"/admin/equipamentos/{c['pc']}/excluir", data={}).status_code == 400
    assert _req(adm, "post", f"/admin/perifericos/{c['mouse_usb']}/excluir", data={}).status_code == 400
    servidor = _entrar(app, banco, "servidor@ifpb.edu.br", Perfil.SERVIDOR)
    assert _req(servidor, "get", f"/admin/equipamentos/{c['pc']}/excluir").status_code == 403
    assert _req(servidor, "get", f"/admin/perifericos/{c['mouse_usb']}/excluir").status_code == 403
    assert not _excluido(banco, Equipamento, c["pc"]) and not _excluido(banco, Periferico, c["mouse_usb"])


# --- Categoria em uso (ALT-004) --------------------------------------------------------------

def test_categoria_em_uso_mostra_os_itens_sem_botao_excluir(adm, c):
    html = _texto(_req(adm, "get", f"/admin/categorias/{c['computador']}/excluir"))
    assert "não pode ser excluída" in html and "PC-01 — Lab 1 (Bloco C)" in html
    assert "btn-danger" not in html   # sem o botão "Excluir"


def test_post_em_categoria_em_uso_da_409_e_nao_exclui(adm, banco, c):
    url = f"/admin/categorias/{c['mouse']}/excluir"
    csrf = _csrf(_texto(_req(adm, "get", "/admin/categorias/nova")))
    resposta = _req(adm, "post", url, data={"csrf_token": csrf})

    assert resposta.status_code == 409
    assert "Mouse USB — em PC-01, Lab 1 (Bloco C)" in _texto(resposta)
    assert not _excluido(banco, Categoria, c["mouse"])


# --- Redução de sala (ALT-005; SPEC-03 §8 cenário 1) ------------------------------------------

def test_reduzir_sala_para_5x5_volta_com_a_lista_dos_equipamentos(adm, banco, c):
    resposta = _postar(adm, f"/admin/salas/{c['sala']}/editar",
                       {"nome": "Lab 1", "bloco": "Bloco C", "largura": "5", "comprimento": "5"})

    assert resposta.status_code == 400
    html = _texto(resposta)
    assert "ficariam fora da sala" in html and "PC-01 — posição 10,00 × 6,00 m" in html
    banco.session.expire_all()
    assert banco.session.get(Sala, c["sala"]).largura_m == Decimal("12")
