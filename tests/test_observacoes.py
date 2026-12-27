"""Testes da Issue #23 (P-023): observações formatadas (SPEC-05 RF-013, UC11).

Obrigatórios: (1) <script> e javascript: removidos; (2) mais de 5.000 caracteres recusado;
(3) o log guarda a versão anterior.
"""
import re
from decimal import Decimal as D

import pytest

from app.domain import texto_rico
from app.models import Categoria, Equipamento, LogEvento, Perfil, Sala, TipoCategoria
from app.services import historico
from tests.test_layout import HTMX, Tela


@pytest.fixture
def lab(banco):
    pc = Categoria(nome="Computador", tipo=TipoCategoria.EQUIPAMENTO, icone="pc-display")
    sala = Sala(nome="Lab 1", bloco="Bloco C", largura_m=D(12), comprimento_m=D(8), observacoes="Antiga")
    banco.session.add_all([pc, sala])
    banco.session.flush()
    e = Equipamento(sala_id=sala.id, categoria_id=pc.id, nome="PC-01", pos_x=D(2), pos_y=D(2))
    banco.session.add(e)
    banco.session.commit()
    return {"sala": sala, "pc": e}


@pytest.fixture
def servidor(app, banco, lab):
    return Tela(app, banco, Perfil.SERVIDOR)


def _logs(banco):
    return banco.session.execute(banco.select(LogEvento).order_by(LogEvento.id)).scalars().all()


def _url(lab, qual):
    return f"/{'salas' if qual == 'sala' else 'equipamentos'}/{lab[qual].id}/observacoes"


# --- Obrigatório 1: limpeza --------------------------------------------------------------------

@pytest.mark.parametrize("texto, limpo", [
    ("<b>ok</b><script>x</script>", "<b>ok</b>"),                       # SPEC-05 §6 cenário 4
    ('<a href="javascript:alert(1)">clique</a>', "<a>clique</a>"),
    ('<a href=" JaVaScRiPt:alert(1)">clique</a>', "<a>clique</a>"),
    ('<a href="data:text/html,x">clique</a>', "<a>clique</a>"),
    ('<a href="/sair">a</a><a href="//mau.com">b</a>', "<a>a</a><a>b</a>"),
    ('<b onclick="x()" style="color:red">oi</b>', "<b>oi</b>"),
    ('<img src=x onerror="x()"><iframe src="https://a.b"></iframe><h1>fim</h1>', "fim"),
    ("<b>negrito</b> <i>itálico</i>", "<b>negrito</b> <i>itálico</i>"),
    ("<ul>\n<li>um</li>\n</ul><ol><li>dois</li></ol>", "<ul>\n<li>um</li>\n</ul><ol><li>dois</li></ol>"),
    ('<a href="https://ifpb.edu.br">IFPB</a>', '<a href="https://ifpb.edu.br">IFPB</a>'),
    ('<a href="http://a.com" target="x">a</a>', '<a href="http://a.com">a</a>'),
    ("<b>aberto", "<b>aberto</b>"),
    ("5 < 6 & 7", "5 &lt; 6 &amp; 7"),
])
def test_limpeza(texto, limpo):
    assert texto_rico.limpar(texto) == limpo
    assert texto_rico.limpar(limpo) == limpo   # limpar de novo não muda nada


@pytest.mark.parametrize("perfil", [Perfil.SERVIDOR, Perfil.ADMINISTRADOR])
@pytest.mark.parametrize("qual", ["sala", "pc"])
def test_grava_limpo_e_mostra_formatado(app, banco, lab, qual, perfil):
    tela = Tela(app, banco, perfil)
    destino = f"/salas/{lab['sala'].id}/planta" + (f"?equipamento={lab['pc'].id}" if qual == "pc" else "")
    resposta = tela.post(_url(lab, qual), {
        "observacoes": '<b>Cuidado</b><script>roubar()</script> <a href="https://a.com">site</a>'})
    assert resposta.status_code == 302 and resposta.location == destino
    banco.session.expire_all()
    assert lab[qual].observacoes == '<b>Cuidado</b> <a href="https://a.com">site</a>'
    html = tela.html(destino)
    assert '<b>Cuidado</b> <a href="https://a.com" rel="noopener noreferrer">site</a>' in html
    assert "roubar" not in html


def test_texto_antigo_sem_limpeza_tambem_e_mostrado_com_seguranca(app, banco, lab):
    lab["sala"].observacoes = "Ligar 5 > 4 & ok <script>mau()</script><b onclick=x>fim</b>"
    banco.session.commit()
    html = Tela(app, banco, Perfil.ESTUDANTE).html(f"/salas/{lab['sala'].id}/planta")
    assert "Ligar 5 &gt; 4 &amp; ok <b>fim</b>" in html and "mau()" not in html


def test_previa_vem_limpa_e_nao_grava(banco, lab, servidor):
    resposta = servidor.post("/observacoes/previa", {"observacoes": "<i>oi</i><script>x()</script>"}, headers=HTMX)
    html = resposta.get_data(as_text=True)
    assert resposta.status_code == 200 and "<i>oi</i>" in html and "x()" not in html and "<html" not in html
    assert _logs(banco) == []


# --- Obrigatório 2: tamanho -------------------------------------------------------------------------

@pytest.mark.parametrize("qual", ["sala", "pc"])
def test_mais_de_5000_e_recusado_com_o_texto_mantido(banco, lab, servidor, qual):
    antes = lab[qual].observacoes
    resposta = servidor.post(_url(lab, qual), {"observacoes": "y" * 5001})
    html = resposta.get_data(as_text=True)
    assert resposta.status_code == 422 and "no máximo 5000 caracteres" in html and "y" * 5001 in html
    banco.session.expire_all()
    assert lab[qual].observacoes == antes and _logs(banco) == []


def test_5000_com_quebras_de_linha_e_aceito(banco, lab, servidor):
    """O navegador conta a quebra como 1 caractere, mas a envia como 2."""
    assert servidor.post(_url(lab, "sala"), {"observacoes": "a\r\n" * 2499 + "ab"}).status_code == 302
    banco.session.expire_all()
    assert lab["sala"].observacoes == "a\n" * 2499 + "ab"


# --- Obrigatório 3: log -------------------------------------------------------------------------------

@pytest.mark.parametrize("qual, entidade", [("sala", "Sala"), ("pc", "Equipamento")])
def test_log_guarda_a_versao_anterior(banco, lab, servidor, qual, entidade):
    primeira = lab[qual].observacoes
    servidor.post(_url(lab, qual), {"observacoes": "<b>v1</b>"})
    servidor.post(_url(lab, qual), {"observacoes": "v2"})
    servidor.post(_url(lab, qual), {"observacoes": "v2"})   # nada mudou: sem log
    um, dois = _logs(banco)
    assert {um.entidade, dois.entidade} == {entidade} and um.acao == "EDITAR_OBSERVACOES"
    assert (um.valor_anterior, um.valor_novo) == ({"observacoes": primeira}, {"observacoes": "<b>v1</b>"})
    assert (dois.valor_anterior, dois.valor_novo) == ({"observacoes": "<b>v1</b>"}, {"observacoes": "v2"})


def test_historico_mostra_so_as_palavras(banco, lab, servidor):
    for texto in ("A & B", "<b>A &amp; B</b>", "<ul><li>um</li><li>dois</li></ul>"):
        servidor.post(_url(lab, "pc"), {"observacoes": texto})
    lista, formato, primeira = historico.do_equipamento(lab["pc"])
    assert primeira.titulo == "editou as observações do equipamento"
    assert [(e.mudancas[0].antes, e.mudancas[0].depois) for e in (primeira, formato, lista)] == [
        ("(vazio)", "A & B"), ("mesmo texto", "outra formatação"), ("A & B", "um\ndois")]


# --- Permissão e telas ------------------------------------------------------------------------------------

def test_estudante_le_mas_nao_edita(app, banco, lab):
    tela = Tela(app, banco, Perfil.ESTUDANTE)
    html = tela.html(f"/salas/{lab['sala'].id}/planta?equipamento={lab['pc'].id}")
    assert "Antiga" in html and "Editar observações" not in html
    for url in (_url(lab, "sala"), _url(lab, "pc")):
        assert tela.get(url).status_code == 403
        assert tela.post(url, {"observacoes": "x"}).status_code == 403
    assert tela.post("/observacoes/previa", {"observacoes": "x"}).status_code == 403
    banco.session.expire_all()
    assert lab["sala"].observacoes == "Antiga"


def test_editor_abre_com_o_texto_e_os_botoes(banco, lab, servidor):
    lab["sala"].observacoes = "A &amp; B &lt;b"
    banco.session.commit()
    html = servidor.html(_url(lab, "sala"))
    caixa = re.search(r"<textarea[^>]*>(.*?)</textarea>", html, re.S).group(1)
    assert caixa == "A &amp; B &amp;lt;b"   # na tela: A & B &lt;b
    for rotulo in ("Negrito", "Itálico", "Lista com marcadores", "Lista numerada", "Link"):
        assert f'aria-label="{rotulo}"' in html
    assert html.count('href="/salas/%d/planta"' % lab["sala"].id) == 1   # Cancelar


def test_formularios_do_administrador_nao_tem_mais_o_campo(app, banco, lab):
    tela = Tela(app, banco, Perfil.ADMINISTRADOR)
    for url in (f"/admin/salas/{lab['sala'].id}/editar", "/admin/salas/nova",
                f"/admin/equipamentos/{lab['pc'].id}/editar"):
        assert 'name="observacoes"' not in tela.html(url)


def test_excluido_ou_inexistente_da_404(app, banco, lab, servidor):
    assert servidor.get("/salas/9999/observacoes").status_code == 404
    assert servidor.get("/equipamentos/9999/observacoes").status_code == 404
