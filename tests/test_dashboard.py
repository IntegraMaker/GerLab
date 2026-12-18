"""Testes da Issue #17 (P-017): dashboard de laboratórios (SPEC-04 RF-022, UC05).

Obrigatórios: (1) contagens por status e totais corretos; (2) filtros por bloco e
por status; (3) estado vazio com atalho "Nova sala" só para o Administrador.
"""
import re
from decimal import Decimal

import pytest

from app.models import (Categoria, Equipamento, Perfil, Sala, StatusEquipamento, TipoCategoria,
                        Usuario)
from app.services import dashboard

SENHA = "Segredo123"
V, A, F = StatusEquipamento.VERDE, StatusEquipamento.AMARELO, StatusEquipamento.VERMELHO


def _req(cliente, metodo, url, **kwargs):
    with cliente.application.app_context():
        return getattr(cliente, metodo)(url, **kwargs)


def _entrar(app, banco, email, perfil):
    usuario = Usuario(nome="Pessoa", email=email, perfil=perfil, ativo=True, confirmado=True)
    usuario.definir_senha(SENHA)
    banco.session.add(usuario)
    banco.session.commit()
    cliente = app.test_client()
    html = _req(cliente, "get", "/entrar").get_data(as_text=True)
    csrf = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html).group(1)
    resposta = _req(cliente, "post", "/entrar",
                    data={"email": email, "senha": SENHA, "csrf_token": csrf})
    assert resposta.status_code == 302
    return cliente, usuario


def _total(html, rotulo):
    """Número do card de total com aquele rótulo (ex.: "Com falha")."""
    return int(re.search(rf'data-total="{rotulo}">(\d+)<', html).group(1))


def _nomes_dos_cards(html):
    return re.findall(r'<h2 class="h5 fw-bold mb-0" id="sala-\d+">([^<]+)</h2>', html)


@pytest.fixture
def campus(banco):
    """Lab 1 (Bloco C): 2 verdes, 1 amarelo, 1 vermelho (+ 1 vermelho EXCLUÍDO).
    Lab 2 (Bloco C): 3 verdes. Lab 3 (Bloco D): sem equipamentos.
    Lab Velho (Bloco D): sala EXCLUÍDA com 1 vermelho."""
    adm = Usuario(nome="Adm", email="dono@ifpb.edu.br", perfil=Perfil.ADMINISTRADOR,
                  ativo=True, confirmado=True)
    adm.definir_senha(SENHA)
    pc = Categoria(nome="Computador", tipo=TipoCategoria.EQUIPAMENTO, icone="pc-display")
    lab1 = Sala(nome="Lab 1", bloco="Bloco C", largura_m=Decimal("12"), comprimento_m=Decimal("8"))
    lab2 = Sala(nome="Lab 2", bloco="Bloco C", largura_m=Decimal("12"), comprimento_m=Decimal("8"))
    lab3 = Sala(nome="Lab 3", bloco="Bloco D", largura_m=Decimal("6"), comprimento_m=Decimal("6"))
    velho = Sala(nome="Lab Velho", bloco="Bloco D", largura_m=Decimal("6"), comprimento_m=Decimal("6"))
    banco.session.add_all([adm, pc, lab1, lab2, lab3, velho])
    banco.session.flush()

    n = 0

    def equip(sala, status):
        nonlocal n
        n += 1
        e = Equipamento(sala_id=sala.id, categoria_id=pc.id, nome=f"PC-{n:02}", status=status,
                        pos_x=Decimal("0.25") + Decimal("0.5") * n, pos_y=Decimal("0.25"))
        banco.session.add(e)
        return e

    for status in (V, V, A, F):
        equip(lab1, status)
    excluido = equip(lab1, F)
    for _ in range(3):
        equip(lab2, V)
    equip(velho, F)
    banco.session.flush()
    excluido.excluir(adm)
    velho.excluir(adm)
    banco.session.commit()
    return {"lab1": lab1.id, "lab2": lab2.id, "lab3": lab3.id}


# --- Teste obrigatório 1: contagens por status e totais -------------------------------------

def test_contagens_por_sala_ignoram_excluidos(app, campus):
    with app.app_context():
        painel = dashboard.montar()

    assert [c.sala.nome for c in painel.cards] == ["Lab 1", "Lab 2", "Lab 3"]
    lab1, lab2, lab3 = painel.cards
    assert (lab1.quantidade(V), lab1.quantidade(A), lab1.quantidade(F), lab1.total) == (2, 1, 1, 4)
    assert (lab2.total, lab2.pior_status) == (3, V)
    assert (lab3.total, lab3.pior_status) == (0, None)
    assert lab1.pior_status == F


def test_totais_do_topo_somam_os_cards(app, banco, campus):
    cliente, _ = _entrar(app, banco, "aluno@ifpb.edu.br", Perfil.ESTUDANTE)
    html = _req(cliente, "get", "/").get_data(as_text=True)

    assert (_total(html, "Salas ativas"), _total(html, "Operacionais"),
            _total(html, "Em manutenção"), _total(html, "Com falha")) == (3, 5, 1, 1)
    assert "Lab Velho" not in html                                 # sala excluída não aparece
    assert "2 operacionais" in html and "1 em manutenção" in html and "1 com falha" in html
    assert "Bloco C · 4 equipamentos" in html and "Nenhum equipamento cadastrado." in html


# --- Teste obrigatório 2: filtros por bloco e por status --------------------------------------

def test_filtro_por_bloco(app, banco, campus):
    cliente, _ = _entrar(app, banco, "aluno@ifpb.edu.br", Perfil.ESTUDANTE)
    html = _req(cliente, "get", "/?bloco=bloco+d").get_data(as_text=True)   # sem diferenciar maiúsculas

    assert _nomes_dos_cards(html) == ["Lab 3"]
    assert _total(html, "Salas ativas") == 1 and _total(html, "Operacionais") == 0
    assert '<option value="Bloco D" selected>' in html


def test_filtro_falha_mostra_so_a_sala_com_falha_e_totais_acompanham(app, banco, campus):
    cliente, _ = _entrar(app, banco, "aluno@ifpb.edu.br", Perfil.ESTUDANTE)
    html = _req(cliente, "get", "/?status=falha").get_data(as_text=True)

    assert _nomes_dos_cards(html) == ["Lab 1"]                       # SPEC-04 §7 cenário 1
    assert (_total(html, "Salas ativas"), _total(html, "Operacionais"),
            _total(html, "Com falha")) == (1, 2, 1)
    assert re.search(r'id="status-falha" value="falha"\s+checked', html)   # filtro marcado


def test_filtros_juntos_e_sem_resultado(app, banco, campus):
    cliente, _ = _entrar(app, banco, "aluno@ifpb.edu.br", Perfil.ESTUDANTE)

    html = _req(cliente, "get", "/?bloco=Bloco+C&status=operacional").get_data(as_text=True)
    assert _nomes_dos_cards(html) == ["Lab 1", "Lab 2"]

    html = _req(cliente, "get", "/?bloco=Bloco+D&status=falha").get_data(as_text=True)
    assert _nomes_dos_cards(html) == [] and "Nenhuma sala encontrada com esses filtros." in html
    assert _total(html, "Salas ativas") == 0


def test_status_desconhecido_vale_como_todos(app, campus):
    with app.app_context():
        assert dashboard.ler_status("qualquer") is None
        assert dashboard.ler_status("FALHA") == F
        assert len(dashboard.montar(status=dashboard.ler_status("xyz")).cards) == 3


def test_pedido_do_htmx_recebe_so_o_pedaco_com_totais_e_cards(app, banco, campus):
    cliente, _ = _entrar(app, banco, "aluno@ifpb.edu.br", Perfil.ESTUDANTE)
    resposta = _req(cliente, "get", "/?status=manutencao", headers={"HX-Request": "true"})
    html = resposta.get_data(as_text=True)

    assert resposta.status_code == 200 and "HX-Request" in resposta.headers["Vary"]
    assert "<html" not in html and "<form" not in html               # só o pedaço
    assert _nomes_dos_cards(html) == ["Lab 1"] and _total(html, "Em manutenção") == 1


def test_formulario_de_filtros_funciona_com_e_sem_javascript(app, banco, campus):
    cliente, _ = _entrar(app, banco, "aluno@ifpb.edu.br", Perfil.ESTUDANTE)
    html = _req(cliente, "get", "/").get_data(as_text=True)

    assert 'method="get"' in html and 'hx-trigger="change"' in html and 'hx-target="#painel"' in html
    assert "<noscript>" in html                                      # botão Filtrar sem JS
    assert re.findall(r'<option value="(Bloco [CD])"', html) == ["Bloco C", "Bloco D"]


# --- Teste obrigatório 3: estado vazio, atalho só para o Administrador ------------------------

def test_sem_salas_administrador_ve_atalho_nova_sala(app, banco):
    cliente, _ = _entrar(app, banco, "adm@ifpb.edu.br", Perfil.ADMINISTRADOR)
    html = _req(cliente, "get", "/").get_data(as_text=True)

    assert "Nenhuma sala cadastrada ainda." in html
    assert 'href="/admin/salas/nova"' in html
    assert "<form method=\"get\"" not in html                        # sem filtros quando vazio


@pytest.mark.parametrize("perfil", [Perfil.ESTUDANTE, Perfil.SERVIDOR])
def test_sem_salas_estudante_e_servidor_nao_veem_atalho(app, banco, perfil):
    cliente, _ = _entrar(app, banco, "outro@ifpb.edu.br", perfil)
    html = _req(cliente, "get", "/").get_data(as_text=True)

    assert "Nenhuma sala cadastrada ainda." in html
    assert "/admin/salas/nova" not in html and "Nova sala" not in html


def test_so_quem_fez_login_ve_o_dashboard(client):
    resposta = client.get("/")
    assert resposta.status_code == 302 and "/entrar" in resposta.headers["Location"]
