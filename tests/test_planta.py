"""Testes da Issue #18 (P-018): planta em escala e painel de detalhes (SPEC-04 RF-023, UC06).

Obrigatórios: (1) viewBox = largura × comprimento; (2) aria-label com nome e status;
(3) Estudante não vê ações de Servidor/Administrador; (4) "Falha · aguardando triagem".
"""
import re
from decimal import Decimal
from pathlib import Path

import pytest

from app.domain.icones import CODIGOS, ICONES
from app.models import (Categoria, Equipamento, Perfil, Periferico, Sala, StatusEquipamento,
                        TipoCategoria, Usuario)
from app.services import equipamentos, planta, salas

SENHA = "Segredo123"
V, A, F = StatusEquipamento.VERDE, StatusEquipamento.AMARELO, StatusEquipamento.VERMELHO
ACOES_ADMIN = (">Editar<", "Excluir", "/admin/")   # "Editar layout" (Issue #21) é outra coisa


def _req(cliente, url, **kwargs):
    with cliente.application.app_context():
        return cliente.get(url, **kwargs)


def _html(cliente, url):
    resposta = _req(cliente, url)
    assert resposta.status_code == 200
    return resposta.get_data(as_text=True)


def _entrar(app, banco, perfil):
    email = f"{perfil.name.lower()}@ifpb.edu.br"
    usuario = Usuario(nome="Pessoa", email=email, perfil=perfil, ativo=True, confirmado=True)
    usuario.definir_senha(SENHA)
    banco.session.add(usuario)
    banco.session.commit()
    cliente = app.test_client()
    csrf = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', _html(cliente, "/entrar")).group(1)
    with app.app_context():
        resposta = cliente.post("/entrar", data={"email": email, "senha": SENHA,
                                                 "csrf_token": csrf})
    assert resposta.status_code == 302
    return cliente, usuario


def _visivel(html):
    """O miolo da página: a barra do topo do Administrador também tem links /admin/."""
    return html.split("<main", 1)[-1]


@pytest.fixture
def lab(banco):
    """Sala 12 × 8 m com um equipamento de cada status; o PC-02 (falha) está no centro."""
    pc = Categoria(nome="Computador", tipo=TipoCategoria.EQUIPAMENTO, icone="pc-display")
    tela = Categoria(nome="Monitor", tipo=TipoCategoria.PERIFERICO, icone="display")
    sala = Sala(nome="Lab 1", bloco="Bloco C", largura_m=Decimal("12"),
                comprimento_m=Decimal("8"), observacoes="Ar desligado <às 18h>.")
    outra = Sala(nome="Lab 2", bloco="Bloco C", largura_m=Decimal("7.50"),
                 comprimento_m=Decimal("5.25"))
    banco.session.add_all([pc, tela, sala, outra])
    banco.session.flush()
    itens = [Equipamento(sala_id=sala.id, categoria_id=pc.id, nome=nome, status=status,
                         pos_x=Decimal(x), pos_y=Decimal(y), localizacao="Bancada 2")
             for nome, status, x, y in [("PC-01", V, "0.25", "0.25"), ("PC-02", F, "6", "4"),
                                        ("PC-03", A, "2.75", "1.25")]]
    banco.session.add_all(itens)
    banco.session.flush()
    banco.session.add(Periferico(equipamento_id=itens[1].id, categoria_id=tela.id, nome="Monitor 24"))
    banco.session.commit()
    return {"sala": sala.id, "outra": outra.id, "pc1": itens[0].id, "pc2": itens[1].id}


# --- Obrigatório 1: escala -----------------------------------------------------------

def test_viewbox_reflete_as_medidas_da_sala(app, banco, lab):
    cliente, _ = _entrar(app, banco, Perfil.ESTUDANTE)
    for sala, esperado in ((lab["sala"], (12, 8)), (lab["outra"], (7.5, 5.25))):
        html = _html(cliente, f"/salas/{sala}/planta")
        caixa = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', html)
        assert (float(caixa.group(1)), float(caixa.group(2))) == esperado


def test_equipamento_e_desenhado_na_posicao_em_metros(app, banco, lab):
    cliente, _ = _entrar(app, banco, Perfil.ESTUDANTE)
    html = _html(cliente, f"/salas/{lab['sala']}/planta")
    assert 'translate(6.0 4.0)' in html   # centro da sala de 12 × 8
    assert 'translate(2.75 1.25)' in html


# --- Obrigatório 2: ícones acessíveis --------------------------------------------------

def test_cada_icone_tem_aria_label_com_nome_e_status(app, banco, lab):
    cliente, _ = _entrar(app, banco, Perfil.ESTUDANTE)
    html = _html(cliente, f"/salas/{lab['sala']}/planta")
    rotulos = re.findall(r'<a class="equipamento [^>]*aria-label="([^"]+)"', html)
    assert rotulos == ["Computador PC-01, Operacional", "Computador PC-02, Falha",
                       "Computador PC-03, Em manutenção"]
    # Nunca só a cor: cada status tem a sua marca, e a falha é quadrada.
    for marca in ("check-lg", "wrench", "x-lg"):
        assert html.count(CODIGOS[marca]) == 1
    assert html.count('<rect class="selo"') == 1


def test_codigos_dos_icones_batem_com_a_fonte(app):
    css = (Path(app.static_folder) / "vendor/bootstrap-icons/bootstrap-icons.min.css").read_text("utf-8")
    assert set(ICONES) <= set(CODIGOS)
    for nome, letra in CODIGOS.items():
        assert f'.bi-{nome}::before{{content:"\\{ord(letra):x}"}}' in css


# --- Obrigatório 3: ações por perfil -----------------------------------------------------

@pytest.mark.parametrize("perfil", [Perfil.ESTUDANTE, Perfil.SERVIDOR])
def test_painel_sem_acoes_para_quem_nao_pode(app, banco, lab, perfil):
    cliente, _ = _entrar(app, banco, perfil)
    painel = _html(cliente, f"/equipamentos/{lab['pc2']}/detalhes")
    pagina = _visivel(_html(cliente, f"/salas/{lab['sala']}/planta?equipamento={lab['pc2']}"))
    for html in (painel, pagina):
        assert "Monitor 24" in html and "Bancada 2" in html
        for acao in ACOES_ADMIN:
            assert acao not in html


def test_painel_com_acoes_para_o_administrador(app, banco, lab):
    cliente, _ = _entrar(app, banco, Perfil.ADMINISTRADOR)
    painel = _html(cliente, f"/equipamentos/{lab['pc2']}/detalhes")
    for acao in ACOES_ADMIN:
        assert acao in painel
    assert "<html" not in painel   # só o pedaço, para o HTMX


# --- Obrigatório 4: aguardando triagem -------------------------------------------------------

def test_rotulo_aguardando_triagem_so_em_falha_com_solicitacao(app, banco, lab, monkeypatch):
    cliente, _ = _entrar(app, banco, Perfil.ESTUDANTE)
    falha, verde = (f"/equipamentos/{lab[k]}/detalhes" for k in ("pc2", "pc1"))
    html = _html(cliente, falha)
    assert "Falha" in html and "aguardando triagem" not in html

    # Simula a solicitação PENDENTE, que só existe a partir da Issue #28.
    monkeypatch.setattr(planta, "tem_solicitacao_pendente", lambda equipamento: True)
    assert "Falha · aguardando triagem" in _html(cliente, falha)
    assert "aguardando triagem" not in _html(cliente, verde)


# --- Página, exclusões e acesso -----------------------------------------------------------------

def test_pagina_mostra_observacoes_ocorrencias_e_link_no_dashboard(app, banco, lab):
    cliente, _ = _entrar(app, banco, Perfil.ESTUDANTE)
    html = _html(cliente, f"/salas/{lab['sala']}/planta")
    assert "Ar desligado &lt;às 18h&gt;." in html
    assert "Ocorrências recentes" in html and "Nenhuma ocorrência registrada." in html
    assert f'href="/salas/{lab["sala"]}/planta"' in _html(cliente, "/")


def test_excluidos_nao_aparecem(app, banco, lab):
    cliente, _ = _entrar(app, banco, Perfil.ESTUDANTE)
    _, admin = _entrar(app, banco, Perfil.ADMINISTRADOR)
    equipamentos.excluir(admin, banco.session.get(Equipamento, lab["pc2"]))
    banco.session.commit()
    assert "PC-02" not in _html(cliente, f"/salas/{lab['sala']}/planta")
    assert "não está mais nesta sala" in _html(cliente, f"/equipamentos/{lab['pc2']}/detalhes")

    salas.excluir(admin, banco.session.get(Sala, lab["sala"]))
    banco.session.commit()
    assert _req(cliente, f"/salas/{lab['sala']}/planta").status_code == 404


def test_equipamento_de_outra_sala_ou_invalido_nao_abre_na_planta(app, banco, lab):
    cliente, _ = _entrar(app, banco, Perfil.ESTUDANTE)
    for url in (f"/salas/{lab['outra']}/planta?equipamento={lab['pc2']}",
                f"/salas/{lab['sala']}/planta?equipamento=abc"):
        assert "não está mais nesta sala" in _html(cliente, url)


def test_sem_login_vai_para_a_entrada(app, banco, lab):
    for url in (f"/salas/{lab['sala']}/planta", f"/equipamentos/{lab['pc1']}/detalhes"):
        resposta = _req(app.test_client(), url)
        assert resposta.status_code == 302 and "/entrar" in resposta.location


# --- Issue #19: planta interativa ------------------------------------------------------------------

def test_controles_de_zoom_tem_nome_acessivel(app, banco, lab):
    """Obrigatório 1 da #19."""
    cliente, _ = _entrar(app, banco, Perfil.ESTUDANTE)
    html = _html(cliente, f"/salas/{lab['sala']}/planta")
    botoes = re.findall(r'<button type="button"[^>]*data-zoom="(\w+)"\s+aria-label="([^"]+)"', html)
    assert botoes == [("menos", "Afastar"), ("mais", "Aproximar"), ("tudo", "Ajustar à tela")]
    barra = re.search(r'<input type="range"[^>]*>', html).group(0)   # ALT-007
    for atributo in ('min="1"', 'max="8"', 'aria-label="Quantidade de zoom"'):
        assert atributo in barra
    assert re.search(r'id="planta-controles"[^>]*\shidden>', html)   # só o JavaScript mostra
    assert "js/planta.js" in html


def test_icones_tem_tabindex_e_ordem_por_nome(app, banco, lab):
    """Obrigatório 2 da #19: Tab percorre os ícones por nome, qualquer que seja a posição."""
    sala = banco.session.get(Sala, lab["sala"])
    categoria = banco.session.get(Equipamento, lab["pc1"]).categoria_id
    banco.session.add(Equipamento(sala_id=sala.id, categoria_id=categoria, nome="PC-00", status=V,
                                  pos_x=Decimal("11"), pos_y=Decimal("7")))
    banco.session.commit()
    cliente, _ = _entrar(app, banco, Perfil.ESTUDANTE)
    html = _html(cliente, f"/salas/{lab['sala']}/planta")
    icones = re.findall(r'<a class="equipamento [^>]*tabindex="(-?\d+)"[^>]*aria-label="\w+ (PC-\d+),', html)
    assert icones == [("0", "PC-00"), ("0", "PC-01"), ("0", "PC-02"), ("0", "PC-03")]
    assert html.index("</svg>") < html.index('id="planta-controles"')   # botões depois dos ícones
